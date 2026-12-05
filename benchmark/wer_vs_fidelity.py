"""WER vs task fidelity: does a standard transcript metric predict the action?

For every scored trial-1 voice call (headline cases, per each dataset's
analysis.json exclusion) compare the system's own transcript of the critical
turn (turn 1, the switch turn) against the reference script for that variant:
WER, CER, and a transcript-level critical-value check (VoiceCodeBench-style:
did the transcript contain the expected target value?). Then set these
against the deterministic grader's target_pass.

Rerunnable: reads benchmark/hard_runs, hard_v3_runs, hard_v3b_runs through
hard_report.collect (which ignores */superseded/). No network calls.

    ../.polyglot-venv/bin/python -m benchmark.wer_vs_fidelity
"""
import argparse
import csv
import json
import random
import statistics as st
from collections import Counter, defaultdict
from pathlib import Path

from benchmark.hard_report import collect, dataset_dir, is_text
from benchmark.hard_run import caller_turns
from benchmark.textnorm import analyze, base_norm, edit_counts, error_rate

ROOT = Path(__file__).resolve().parent
RUN_DIRS = [ROOT/"hard_runs", ROOT/"hard_v3_runs", ROOT/"hard_v3b_runs"]
OUT = ROOT/"wer_results"
CRITICAL_TURN = 1

# ---- shared loading helpers (also used by benchmark/grader_audit) ----------
_DS = {}


def dataset(runs):
    dd = dataset_dir(Path(runs))
    if dd not in _DS:
        data = json.loads((dd/"cases.json").read_text())
        mp = dd/"audio"/"manifest.json"
        man = json.loads(mp.read_text()) if mp.exists() else []
        _DS[dd] = {"dir": dd, "data": data, "cases": {c["id"]: c for c in data["cases"]},
                   "by_sha": {m["sha256"]: m for m in man},
                   "by_key": {(m["case_id"], m["variant"], m["turn"]): m for m in man}}
    return _DS[dd]


def case_of(row):
    return dataset(row["_runs"])["cases"][row["case_id"]]


def reference_turn(row, turn):
    """Reference script of the audio actually played: manifest entry matched by
    the call's recorded audio sha256; falls back to cases.json text."""
    ds = dataset(row["_runs"])
    hashes = row.get("audio_hashes") or []
    if not is_text(row["system"]) and turn < len(hashes) and hashes[turn] in ds["by_sha"]:
        return ds["by_sha"][hashes[turn]]["reference"], "manifest_sha"
    return caller_turns(ds["data"], case_of(row), row["variant"])[turn], "cases_json"


def load_rows(run_dirs=None):
    return collect([d for d in (run_dirs or RUN_DIRS) if Path(d).exists()])


def scored(rows, trial=1, voice=True, headline=True):
    return [r for r in rows if r["status"] == "ok" and r["trial"] == trial
            and (not voice or not is_text(r["system"]))
            and (not headline or not r["_excluded"])]


def call_dir(row):
    base = Path(row["_runs"])/row["system"]
    if row["trial"] > 1: base = base/f"trial-{row['trial']}"
    return base/"calls"/row["case_id"]/row["variant"]


def submissions(row):
    p = call_dir(row)/"submissions.json"
    return json.loads(p.read_text()) if p.exists() else []


def failure_mode(row):
    if row["target_pass"]: return "pass"
    if "submission_protocol" in (row.get("critical_failures") or []): return "protocol"
    if not row.get("prediction") and submissions(row):
        return "schema"  # a tool call whose record_json is absent (flat args) or invalid JSON
    return "target_wrong"


def architecture(system):
    if system.startswith("deepgram"): return "cascade (Nova-3 ASR text IS the LLM input)"
    if system.startswith("gemini-live"): return "native speech-to-speech (input transcript is a side channel)"
    if system.startswith("text-control"): return "text control"
    return "other"


# ---- transcript-level critical-value check -----------------------------------
DIGIT_FIELDS = {"contact_phone", "account_id", "seats", "budget_usd", "budget_amount",
                "discount_percent", "close_date", "order_id"}
LEXICON = {
    ("currency", "EGP"): ["egp", "egyptian pound", "pound", "جنيه", "livre"],
    ("currency", "PLN"): ["pln", "zloty", "zlotys", "złot", "zł"],
    ("currency", "SAR"): ["sar", "riyal", "rial", "ريال"],
    ("currency", "AED"): ["aed", "dirham", "درهم", "درهم"],
    ("currency", "EUR"): ["eur", "euro", "يورو"],
    ("currency", "USD"): ["usd", "dollar", "دولار"],
    ("day", "thursday"): ["thursday", "jeudi", "czwart", "الخميس", "خميس"],
    ("day", "friday"): ["friday", "vendredi", "piąt", "الجمعه", "جمعه"],
    ("deadline", "wednesday"): ["wednesday", "mercredi", "środ", "الاربعاء", "اربعاء"],
    ("time", "afternoon"): ["afternoon", "après midi", "apres midi", "po południu",
                            "بعد الظهر", "بعد الضهر", "العصر"],
    ("company", "Birchwood Health"): ["birchwood health"],
    ("item", "charger"): ["charger", "chargeur", "ładowar", "شاحن"],
    ("request", "refund"): ["refund", "rembours", "zwrot", "استرداد", "استرجاع"],
    ("request", "replacement"): ["replacement", "remplacement", "wymian", "بديل", "استبدال"],
}


def _lex_hit(text, terms):
    t = " "+text+" "
    return any(base_norm(x) in t for x in terms)


def target_check(field, value, ref, hyp):
    """True/False if the target value is lexically checkable, else None.
    Digit fields: the expected digit string V must occur as a number or (len>=3)
    inside the transcript's digit stream. If V is not literally present even in
    the reference (repairs like '...4479, not 4479: 4497'), require the whole
    spoken digit stream of the turn to be transcribed exactly. Lexical fields:
    a surface form of the value in any of en/fr/pl/ar. Inferential fields
    (status, commitment, None) are not checkable."""
    if value is None: return None, "n/a: null target"
    if field in DIGIT_FIELDS:
        if field == "close_date":
            v = str(int(str(value)[-2:]))
        else:
            v = "".join(ch for ch in str(value) if ch.isdigit())
        if not v: return None, "n/a"

        def has(a):
            return v in a["numbers"] or (len(v) >= 3 and v in a["stream"])
        if has(hyp):
            return True, f"value {v} literally in transcript"
        if has(ref):
            return False, f"value {v} missing from transcript"
        if ref["stream"]:
            return hyp["stream"] == ref["stream"], f"repair: all digits of turn ({ref['stream']}) exact?"
        return None, "n/a: value not spoken as digits"
    terms = LEXICON.get((field, value))
    if not terms: return None, "n/a: inferential field"
    if not _lex_hit(ref["text"], terms): return None, "n/a: not lexical in reference"
    return _lex_hit(hyp["text"], terms), "surface form present"


def call_record(row):
    ref_text, ref_src = reference_turn(row, CRITICAL_TURN)
    hyp_text = (row.get("user_transcripts") or {}).get(str(CRITICAL_TURN)) or ""
    ref, hyp = analyze(ref_text), analyze(hyp_text)
    s, d, i = edit_counts(ref["tokens"], hyp["tokens"])
    case = case_of(row)
    checks = {}
    for f in case["targets"]:
        checks[f] = target_check(f, case["expected"].get(f), ref, hyp)
    vals = [c[0] for c in checks.values() if c[0] is not None]
    crit = None if not vals else all(vals)
    pred = row.get("prediction") or {}
    mode = failure_mode(row)
    if mode == "schema":
        subs = submissions(row)
        pred = {k: v for k, v in (subs[-1].get("parameters") or {}).items()}
        pred = {f"{k} (flat arg)": v for k, v in pred.items() if k in case["targets"]} or pred
    return {
        "dataset": dataset_dir(Path(row["_runs"])).name, "system": row["system"],
        "architecture": architecture(row["system"]), "case_id": row["case_id"],
        "variant": row["variant"], "language_pair": row["language_pair"],
        "dialect": row.get("dialect"), "phenomena": "|".join(row.get("phenomena") or []),
        "target_pass": int(bool(row["target_pass"])), "all_pass": int(bool(row["all_pass"])),
        "failure_mode": mode,
        "targets": "|".join(case["targets"]),
        "expected": json.dumps({f: case["expected"].get(f) for f in case["targets"]}, ensure_ascii=False),
        "submitted": json.dumps(pred if mode == "schema" else
                                {f: pred.get(f, "<missing>") for f in case["targets"]}, ensure_ascii=False),
        "wer": round(error_rate(ref["tokens"], hyp["tokens"]), 4),
        "cer": round(error_rate(list("".join(ref["tokens"])), list("".join(hyp["tokens"]))), 4),
        "wer_raw_no_itn": round(error_rate(ref["raw_tokens"], [t for t in hyp["raw_tokens"] if t != "\x00"])
                                if ref["raw_tokens"] else 0, 4),
        "ref_tokens": len(ref["tokens"]), "hyp_tokens": len(hyp["tokens"]),
        "sub": s, "del": d, "ins": i,
        "hyp_coverage": round(len(hyp["tokens"])/max(1, len(ref["tokens"])), 3),
        "transcript_missing": int(not hyp_text.strip()),
        "digits_exact": "" if not ref["stream"] else int(hyp["stream"] == ref["stream"]),
        "ref_digits": ref["stream"], "hyp_digits": hyp["stream"],
        "number_groups_match": int(ref["numbers"] == hyp["numbers"]),
        "critical_value_in_transcript": "" if crit is None else int(crit),
        "critical_checks": json.dumps({f: c[0] for f, c in checks.items()}),
        "critical_check_rule": "; ".join(f"{f}: {c[1]}" for f, c in checks.items()),
        "reference_source": ref_src,
        "reference": ref_text, "transcript": hyp_text,
        "ref_norm": ref["text"], "hyp_norm": hyp["text"],
        "agent_turn1": (row.get("agent_text") or {}).get("1", ""),
        "agent_turn2": (row.get("agent_text") or {}).get("2", ""),
    }


# ---- statistics ----------------------------------------------------------------
def q(xs, p):
    xs = sorted(xs)
    if not xs: return float("nan")
    k = (len(xs)-1)*p; f = int(k); c = min(f+1, len(xs)-1)
    return xs[f]+(xs[c]-xs[f])*(k-f)


def auroc(fail_scores, pass_scores):
    """P(WER of a failing call > WER of a passing call), ties count 1/2."""
    if not fail_scores or not pass_scores: return float("nan")
    w = sum((f > p)+0.5*(f == p) for f in fail_scores for p in pass_scores)
    return w/(len(fail_scores)*len(pass_scores))


def within_case_auroc(recs, key="wer"):
    """Only compares failing vs passing calls of the same system and case
    (removes case difficulty / language as a confound)."""
    groups = defaultdict(list)
    for r in recs: groups[(r["system"], r["dataset"], r["case_id"])].append(r)
    w = n = 0
    for g in groups.values():
        F = [r[key] for r in g if not r["target_pass"]]
        P = [r[key] for r in g if r["target_pass"]]
        for f in F:
            for p in P:
                w += (f > p)+0.5*(f == p); n += 1
    return (w/n if n else float("nan")), n


def pearson(x, y):
    if len(x) < 3 or len(set(x)) < 2 or len(set(y)) < 2: return float("nan")
    mx, my = st.mean(x), st.mean(y)
    sx = sum((a-mx)**2 for a in x)**.5; sy = sum((b-my)**2 for b in y)**.5
    return sum((a-mx)*(b-my) for a, b in zip(x, y))/(sx*sy)


def ranks(x):
    order = sorted(range(len(x)), key=lambda i: x[i]); r = [0.0]*len(x); i = 0
    while i < len(x):
        j = i
        while j+1 < len(x) and x[order[j+1]] == x[order[i]]: j += 1
        for k in range(i, j+1): r[order[k]] = (i+j)/2+1
        i = j+1
    return r


def boot_ci(recs, fn, n=2000, seed=0):
    rng = random.Random(seed); vals = []
    for _ in range(n):
        s = [recs[rng.randrange(len(recs))] for _ in recs]
        v = fn(s)
        if v == v: vals.append(v)
    return (q(vals, .025), q(vals, .975)) if vals else (float("nan"), float("nan"))


def f3(x):
    return "-" if x is None or x != x else f"{x:.3f}"


def pc(x):
    return "-" if x is None or x != x else f"{100*x:.1f}%"


def table(headers, lines):
    out = ["| "+" | ".join(headers)+" |", "|"+"|".join("---" for _ in headers)+"|"]
    out += ["| "+" | ".join(str(x).replace("|", "\\|").replace("\n", " ") for x in l)+" |" for l in lines]
    return out


def dist_row(label, xs):
    return [label, len(xs), f3(st.mean(xs)) if xs else "-", f3(q(xs, .5)), f3(q(xs, .25)), f3(q(xs, .75)),
            pc(sum(x <= .10 for x in xs)/len(xs)) if xs else "-",
            pc(sum(x <= .20 for x in xs)/len(xs)) if xs else "-"]


def clip(s, n=160):
    s = (s or "").replace("\n", " ")
    return s if len(s) <= n else s[:n-1]+"…"


def build_report(recs):
    L = []
    systems = sorted({r["system"] for r in recs})
    P = [r for r in recs if r["target_pass"]]; F = [r for r in recs if not r["target_pass"]]
    L += ["# WER vs task fidelity: a failure that transcript metrics miss", "",
          "Generated by `benchmark/wer_vs_fidelity.py` (rerunnable, no network). "
          "Per-call data: `calls.csv`.", "",
          "**Question.** If we scored these voice agents the way ASR/voice benchmarks usually do — "
          "word error rate of the system's transcript, or a transcript-level check that the critical "
          "value was heard (VoiceCodeBench-style) — would we find the failures that the action-level "
          "grader (`target_pass`: the submitted tool call has the caller's final value for the target "
          "fields) finds?", ""]
    L += ["## Scope and method", "",
          f"- Calls: every `status == ok`, trial-1, **voice** call in "
          f"{', '.join(sorted({r['dataset'] for r in recs}))} (`*/superseded/` ignored via "
          "`hard_report.collect`), headline cases only (each dataset's `analysis.json` exclusion, "
          f"e.g. `relative_date` in v3). n = **{len(recs)}** calls "
          f"({len(P)} pass, {len(F)} fail) across {len(systems)} systems.",
          "- Critical turn = turn 1 (the code-switched / self-repair turn). Hypothesis = the "
          "system's own transcript of that turn (`user_transcripts['1']`): Gemini Live "
          "`input_audio_transcription`, or Deepgram Voice Agent's Nova-3 (`multi`) ASR. Reference = "
          "the exact script rendered to the caller WAV (looked up in the audio manifest by the "
          "call's recorded audio sha256; "
          f"{sum(r['reference_source'] == 'manifest_sha' for r in recs)}/{len(recs)} matched).",
          "- Normalization (`benchmark/textnorm.py`, identical for ref and hyp): lowercase; strip "
          "punctuation; strip Arabic diacritics/tatweel and unify alef/ta-marbuta/alef-maqsura and "
          "Persian ya/kaf; Arabic-Indic digits → ASCII; split Latin/Arabic/digit boundaries; merge "
          "spelled letters (`g r` → `gr`); a rule-based inverse text normalization for en/fr/pl/ar "
          "number words (incl. French vigesimal, Polish case forms, Arabic dialect forms and "
          "reversed unit-and-tens) → digits; **every number is then split into one token per "
          "digit** so that grouping (`zero five five` vs `055` vs `05 5`) is never an error but each "
          "wrong digit is. Arabic is tokenized on whitespace after normalization (clitics are not "
          "segmented — ASR outputs and the scripts both write clitics attached). "
          "`wer_raw_no_itn` in the CSV is the same without ITN, for reference only.",
          "- CER = character edit rate over the normalized token string without spaces.",
          "- `critical_value_in_transcript`: for each target field with a lexically checkable value "
          "— digits for phones/IDs/amounts/seats/percent/day-of-month (the expected digit string must "
          "appear; when the final value is only assembled by a repair, e.g. *'…4479. Sorry, not "
          "4479: 4497'*, the whole digit stream of the turn must be exact), or a surface form for "
          "currency/day/time/item/request/company in en/fr/pl/ar. Inferential targets "
          "(budget_status, commitment, availability, null targets) are not checkable at transcript "
          "level and are left blank.", ""]
    L += ["> **Caveat — Gemini Live's input transcript is a side channel.** For "
          "`gemini-live-*` the transcript comes from a separate input-transcription feature of the "
          "Live API; the model acts on the audio itself, so the transcript is not necessarily what "
          "the model \"understood\" (it can be truncated or paraphrased while the action is right, "
          "and can be right while the action is wrong). For the Deepgram cascade the ASR text *is* "
          "the LLM's input, so there a low-WER failure is unambiguously a reasoning/state failure "
          "downstream of correct hearing.", ""]

    # distributions
    L += ["## 1. WER distribution, passing vs failing calls", ""]
    hdr = ["group", "n", "mean WER", "median", "p25", "p75", "share WER≤10%", "share WER≤20%"]
    lines = [dist_row("all — pass", [r["wer"] for r in P]), dist_row("all — FAIL", [r["wer"] for r in F])]
    for s in systems:
        lines.append(dist_row(f"{s} — pass", [r["wer"] for r in P if r["system"] == s]))
        lines.append(dist_row(f"{s} — FAIL", [r["wer"] for r in F if r["system"] == s]))
    L += table(hdr, lines) + [""]
    L += ["CER (same grouping):", ""]
    lines = [dist_row("all — pass", [r["cer"] for r in P]), dist_row("all — FAIL", [r["cer"] for r in F])]
    for s in systems:
        lines.append(dist_row(f"{s} — pass", [r["cer"] for r in P if r["system"] == s]))
        lines.append(dist_row(f"{s} — FAIL", [r["cer"] for r in F if r["system"] == s]))
    L += table(["group", "n", "mean CER", "median", "p25", "p75", "share CER≤10%", "share CER≤20%"], lines) + [""]

    # bins
    L += ["### Failure rate by WER bin", ""]
    bins = [("WER = 0", lambda w: w == 0), ("0 < WER ≤ 10%", lambda w: 0 < w <= .1),
            ("10% < WER ≤ 20%", lambda w: .1 < w <= .2), ("20% < WER ≤ 50%", lambda w: .2 < w <= .5),
            ("WER > 50%", lambda w: w > .5)]
    lines = []
    for name, fn in bins:
        g = [r for r in recs if fn(r["wer"])]
        row = [name, len(g), sum(not r["target_pass"] for r in g), pc(sum(not r["target_pass"] for r in g)/len(g)) if g else "-"]
        for s in systems:
            gs = [r for r in g if r["system"] == s]
            row.append(f"{sum(not r['target_pass'] for r in gs)}/{len(gs)}")
        lines.append(row)
    L += table(["WER bin", "calls", "fails", "fail rate"]+[f"{s} fails/n" for s in systems], lines) + [""]

    # correlation
    L += ["## 2. Does WER predict failure?", ""]
    lines = []
    for label, g in [("all voice calls", recs)]+[(s, [r for r in recs if r["system"] == s]) for s in systems]:
        if not g: continue
        fail = [1-r["target_pass"] for r in g]; w = [r["wer"] for r in g]; c = [r["cer"] for r in g]
        a = auroc([r["wer"] for r in g if not r["target_pass"]], [r["wer"] for r in g if r["target_pass"]])
        lo, hi = boot_ci(g, lambda s: auroc([r["wer"] for r in s if not r["target_pass"]],
                                            [r["wer"] for r in s if r["target_pass"]]))
        wc, npairs = within_case_auroc(g)
        lines.append([label, len(g), sum(fail), f3(pearson(w, fail)), f3(pearson(ranks(w), fail)),
                      f3(pearson(c, fail)), f"{f3(a)} [{f3(lo)}, {f3(hi)}]", f"{f3(wc)} ({npairs} pairs)"])
    L += table(["calls", "n", "fails", "r(WER, fail) point-biserial", "r(rank WER, fail)",
                "r(CER, fail)", "AUROC of WER for fail [95% bootstrap]",
                "within-case AUROC (same system+case)"], lines) + [""]
    L += ["AUROC 0.5 = WER carries no information about failure; 1.0 = every failing call has "
          "higher WER than every passing call. The within-case column only compares a failing and "
          "a passing call of the same system on the same case (different variants), removing case "
          "difficulty and language from the comparison.", ""]

    # low WER fails
    L += ["## 3. Key table — low WER, task still FAILS", ""]
    lines = []
    for thr in (.0, .05, .10, .20):
        g = [r for r in F if r["wer"] <= thr]
        lines.append([f"WER ≤ {int(thr*100)}%", len(g), pc(len(g)/len(F)) if F else "-",
                      sum(r["failure_mode"] == "target_wrong" for r in g),
                      sum(r["failure_mode"] == "protocol" for r in g),
                      sum(r["failure_mode"] == "schema" for r in g),
                      sum(r["critical_value_in_transcript"] == 1 for r in g)])
    L += table(["threshold", "failing calls at/below", "share of all failures",
                "wrong target value submitted", "protocol failure (no/early/double submit)",
                "schema failure (flat args or invalid record_json)",
                "…of which transcript has the critical value"], lines) + [""]
    low = sorted([r for r in F if r["wer"] <= .20], key=lambda r: (r["wer"], r["system"], r["case_id"]))
    L += [f"All {len(low)} failing calls with WER ≤ 20% (sorted by WER):", ""]
    L += table(["system", "case", "variant", "WER", "CER", "value in transcript", "failure",
                "expected (targets)", "submitted", "system transcript of turn 1"],
               [[r["system"], r["case_id"], r["variant"], pc(r["wer"]), pc(r["cer"]),
                 {1: "yes", 0: "no", "": "n/a"}[r["critical_value_in_transcript"]], r["failure_mode"],
                 r["expected"], r["submitted"], clip(r["transcript"], 140)] for r in low]) + [""]

    # 2x2
    L += ["## 4. Transcript-level check vs action (VoiceCodeBench-style)", ""]
    chk = [r for r in recs if r["critical_value_in_transcript"] != ""]
    L += [f"{len(chk)}/{len(recs)} calls have at least one lexically checkable target.", ""]
    lines = []
    for label, g in [("all", chk)]+[(s, [r for r in chk if r["system"] == s]) for s in systems]:
        a = sum(r["critical_value_in_transcript"] == 1 and r["target_pass"] for r in g)
        b = sum(r["critical_value_in_transcript"] == 1 and not r["target_pass"] for r in g)
        c = sum(r["critical_value_in_transcript"] == 0 and r["target_pass"] for r in g)
        d = sum(r["critical_value_in_transcript"] == 0 and not r["target_pass"] for r in g)
        agree = (a+d)/len(g) if g else float("nan")
        lines.append([label, len(g), a, b, c, d, pc(agree),
                      pc(b/(a+b)) if a+b else "-"])
    L += table(["calls", "n", "heard ✓ / action ✓", "**heard ✓ / action ✗**",
                "heard ✗ / action ✓", "heard ✗ / action ✗", "transcript check = action",
                "P(action fails | transcript check passes)"], lines) + [""]
    hb = sorted([r for r in chk if r["critical_value_in_transcript"] == 1 and not r["target_pass"]],
                key=lambda r: (r["system"], r["case_id"], r["variant"]))
    L += [f"### Heard it, acted wrong ({len(hb)} calls): transcript contains the critical value, "
          "submission does not", ""]
    L += table(["system", "case", "variant", "WER", "failure", "expected", "submitted", "transcript"],
               [[r["system"], r["case_id"], r["variant"], pc(r["wer"]), r["failure_mode"], r["expected"],
                 r["submitted"], clip(r["transcript"], 150)] for r in hb]) + [""]
    vv = sorted([r for r in chk if r["critical_value_in_transcript"] == 0 and r["target_pass"]],
                key=lambda r: (r["system"], r["case_id"], r["variant"]))
    L += [f"### Transcript lacks the value, action right ({len(vv)} calls)", "",
          "For Gemini Live this is the side-channel caveat in action (the model heard more than its "
          "transcript shows); for the cascade it means the LLM recovered the value from context "
          "(e.g. a later turn) despite an ASR error.", ""]
    L += table(["system", "case", "variant", "WER", "check rule", "expected", "transcript"],
               [[r["system"], r["case_id"], r["variant"], pc(r["wer"]), clip(r["critical_check_rule"], 70),
                 r["expected"], clip(r["transcript"], 150)] for r in vv]) + [""]
    dg = [r for r in recs if r["digits_exact"] != ""]
    if dg:
        a = sum(r["digits_exact"] == 1 and r["target_pass"] for r in dg)
        b = sum(r["digits_exact"] == 1 and not r["target_pass"] for r in dg)
        c = sum(r["digits_exact"] == 0 and r["target_pass"] for r in dg)
        d = sum(r["digits_exact"] == 0 and not r["target_pass"] for r in dg)
        L += ["Stricter variant — *every* digit of the critical turn transcribed exactly "
              f"(turns that contain numbers, n={len(dg)}): digits exact & pass {a}, "
              f"**digits exact & FAIL {b}**, digits wrong & pass {c}, digits wrong & fail {d}.", ""]

    # side-channel evidence
    trunc = [r for r in recs if r["hyp_coverage"] < .6]
    L += ["## 5. What WER actually tracks here (honest reading)", ""]
    by_arch = defaultdict(list)
    for r in recs: by_arch[r["architecture"]].append(r)
    for arch, g in sorted(by_arch.items()):
        t = [r for r in g if r["hyp_coverage"] < .6]
        L.append(f"- {arch}: {len(g)} calls, median WER {f3(q([r['wer'] for r in g], .5))}; "
                 f"{len(t)} transcripts cover <60% of the reference tokens "
                 f"(truncated/paraphrased), of which {sum(r['target_pass'] for r in t)} still pass.")
    for arch, g in sorted(by_arch.items()):
        f = [r for r in g if not r["target_pass"]]
        L.append(f"- {arch}: {sum(r['wer'] <= .10 for r in f)}/{len(f)} failures have WER ≤ 10%.")
    L.append(f"- By variant (median WER pass / fail): " + "; ".join(
        f"{v}: {f3(q([r['wer'] for r in P if r['variant'] == v], .5))} / "
        f"{f3(q([r['wer'] for r in F if r['variant'] == v], .5))}"
        for v in ("english", "mixed", "intra", "native")))
    L.append("")
    return L, low, hb, vv


def autosummary(recs, low, hb):
    P = [r for r in recs if r["target_pass"]]; F = [r for r in recs if not r["target_pass"]]
    a = auroc([r["wer"] for r in F], [r["wer"] for r in P])
    wc, n = within_case_auroc(recs)
    l10 = [r for r in F if r["wer"] <= .10]; l20 = [r for r in F if r["wer"] <= .20]
    return ["## Headline numbers (auto-computed)", "",
            f"- {len(recs)} scored voice calls; {len(F)} fail `target_pass`.",
            f"- **{len(l10)} of {len(F)} failures ({pc(len(l10)/len(F)) if F else '-'}) have WER ≤ 10%; "
            f"{len(l20)} ({pc(len(l20)/len(F)) if F else '-'}) have WER ≤ 20%** on the critical turn.",
            f"- Median WER: pass {f3(q([r['wer'] for r in P], .5))}, fail {f3(q([r['wer'] for r in F], .5))}. "
            f"AUROC of WER for predicting failure {f3(a)} (within-case {f3(wc)}, {n} pairs).",
            f"- {len(hb)} failing calls whose own transcript contains the expected critical value "
            "(a transcript-level eval would mark them correct).", ""]


def examples(low):
    """Most striking low-WER failures: lowest WER, wrong value (not protocol),
    transcript contains the value; at most one per case."""
    out, seen = [], set()
    cand = sorted(low, key=lambda r: (r["failure_mode"] != "target_wrong", not r["number_groups_match"],
                                      r["critical_value_in_transcript"] != 1, r["wer"]))
    per_sys = Counter()
    for r in cand:
        if r["case_id"] in seen or per_sys[r["system"]] >= 2: continue
        seen.add(r["case_id"]); per_sys[r["system"]] += 1; out.append(r)
        if len(out) == 3: break
    L = ["## 6. Most striking low-WER failures (auto-selected: wrong value, value present in "
         "transcript, number grouping identical to the script, lowest WER, one per case, ≤2 per system)", ""]
    L += ["Side by side — the same call through three evaluators:", ""]
    L += table(["call", "WER eval (critical turn)", "transcript value check", "action grader (target_pass)"],
               [[f"{r['system']} · {r['case_id']} · {r['variant']}", f"WER {pc(r['wer'])} → looks perfect",
                 "value present → PASS" if r["critical_value_in_transcript"] == 1 else "value absent → FAIL",
                 f"submitted {r['submitted']} vs gold {r['expected']} → **FAIL**"] for r in out]) + [""]
    for k, r in enumerate(out, 1):
        L += [f"### {k}. {r['system']} · {r['case_id']} · {r['variant']} — WER {pc(r['wer'])}, "
              f"CER {pc(r['cer'])}", "",
              f"- Reference (turn 1): {r['reference']}",
              f"- System transcript: {r['transcript']}",
              f"- Normalized ref: `{r['ref_norm']}`",
              f"- Normalized hyp: `{r['hyp_norm']}`  (S={r['sub']} D={r['del']} I={r['ins']} "
              f"over {r['ref_tokens']} ref tokens)",
              f"- Expected target: `{r['expected']}` · Submitted: `{r['submitted']}` · "
              f"value in transcript: {r['critical_value_in_transcript']}",
              f"- Agent said after turn 1: \"{clip(r['agent_turn1'], 300)}\"", ""]
    return L, out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--runs", type=Path, nargs="+", default=RUN_DIRS)
    p.add_argument("--out", type=Path, default=OUT)
    args = p.parse_args()
    rows = scored(load_rows(args.runs))
    recs = [call_record(r) for r in rows]
    recs.sort(key=lambda r: (r["dataset"], r["system"], r["case_id"], r["variant"]))
    args.out.mkdir(parents=True, exist_ok=True)
    with open(args.out/"calls.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(recs[0])); w.writeheader(); w.writerows(recs)
    body, low, hb, vv = build_report(recs)
    ex, _ = examples(low)
    head, rest = body[:body.index("## Scope and method")], body[body.index("## Scope and method"):]
    notes = (args.out/"NOTES.md").read_text().splitlines() if (args.out/"NOTES.md").exists() else []
    report = head + autosummary(recs, low, hb) + notes + ([""] if notes else []) + rest + ex
    (args.out/"REPORT.md").write_text("\n".join(report)+"\n")
    print("Wrote", args.out/"REPORT.md", "and calls.csv:", len(recs), "calls,",
          sum(not r["target_pass"] for r in recs), "fails,", len(low), "fails with WER<=20%", flush=True)
    return 0


if __name__ == "__main__": raise SystemExit(main())
