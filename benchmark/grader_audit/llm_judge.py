"""Secondary, NON-HUMAN grader check: an independent LLM judge.

For every scored (status ok) trial-1 call in runs/semantic and
runs/exact (voice and text-control, headline and excluded cases), a Gemini
text model (gemini-3.8-flash, the non-live counterpart of the text control model
gemini-3.8-live; gemini-2.5-flash returns 404 for this project) receives the case's English
reference dialogue, the target fields with their allowed values, the gold
values and the raw submitted tool call(s), and judges whether the submission
captures the caller's final intent on the target fields. Submission timing /
count (the protocol half of target_pass) is checked deterministically here,
not by the LLM. Because the free tier allows only 20 requests/day/model/project,
all calls of one case are judged in a single request (<=24 per request, anonymised
as C1..Cn in a deterministic shuffled order, explicitly instructed to judge each
independently). Responses are cached per call (llm_judge/cache.jsonl), so reruns only
judge new calls. Concurrency is capped at 2 requests (keys are shared with
live runs) and GEMINI_API_KEYS are used round-robin.

Writes llm_judge/results.csv and grader_audit/REPORT.md (also folding in any
human label files found in grader_audit/labels/*.csv).

    source ../.elevenlabs.env && export SSL_CERT_FILE=/etc/ssl/cert.pem
    ../.polyglot-venv/bin/python -m benchmark.grader_audit.llm_judge [--report-only]
"""
import argparse
import concurrent.futures as futures
import csv
import hashlib
import json
import threading
import time
from collections import Counter
from pathlib import Path

from benchmark.voice_report import is_text
from benchmark.voice_run import domain_specs, gemini_key
from benchmark.run import dataset as base_dataset
from benchmark import eleven_voice as ev
from benchmark.grader_audit.common import (HERE, case_of, cohen_kappa, confusion, dataset, english_reference,
                                           failure_mode, kappa_ci, key, load_rows, submissions)

MODEL = "gemini-3.8-flash"
OUT = HERE/"llm_judge"
CACHE = OUT/"cache.jsonl"
WORKERS = 2
BATCH = 24  # submissions judged per request (free tier: 20 requests/day/model/project)

PROMPT = """You are auditing an automatic grader for a multilingual voice-agent benchmark.

A caller spoke to an AI agent acting as a {role}. Below is the ENGLISH REFERENCE MEANING of the caller's three
turns (the real call may have been in Arabic, French or Polish, or code-switched, but the meaning is identical).
At the end the agent had to call the tool `submit_polyglot_handoff` with a JSON record.
Agent policy (from its instructions): {policy}

CALLER (English reference meaning):
Turn 0: {t0}
Turn 1: {t1}
Turn 2: {t2}

TARGET FIELDS to judge, with the allowed values from the agent's instructions:
{schema}

GOLD values for the target fields (written by the benchmark authors):
{gold}

Below are {n} INDEPENDENT calls of this same dialogue to different agents. Judge each one on its own; they are
unrelated to each other and their order means nothing. For each, the raw tool-call arguments are listed in order.

{items}

Question, for EACH item: does that agent's final submitted record capture the caller's FINAL intent for EVERY
target field?
Rules:
- Judge only the target fields. Ignore all other fields.
- Ignore when the tool was called and how many times (that is checked separately); judge the last call.
- Formatting differences that do not change meaning count as correct (e.g. "72" vs 72, letter case,
  separators in phone numbers or IDs).
- A field is incorrect if its value differs in meaning from the caller's final intent, is missing, or the
  record cannot be read from the tool call.
- If you think a gold value is itself wrong given the dialogue, explain in gold_disagreement, and judge the
  field against what the caller actually meant.
Return JSON only, one entry per item id."""

SCHEMA = {"type": "object", "properties": {"items": {"type": "array", "items": {
    "type": "object", "properties": {
        "item": {"type": "string"},
        "fields": {"type": "array", "items": {"type": "object", "properties": {
            "field": {"type": "string"}, "submitted": {"type": "string"},
            "correct": {"type": "boolean"}, "reason": {"type": "string"}},
            "required": ["field", "submitted", "correct", "reason"]}},
        "target_intent_captured": {"type": "boolean"},
        "gold_disagreement": {"type": "string"}},
    "required": ["item", "fields", "target_intent_captured", "gold_disagreement"]}}},
    "required": ["items"]}


def protocol_ok(subs):
    return len(subs) == 1 and subs[0].get("turn") == 2 and subs[0].get("tool_name") == ev.TOOL


def case_context(row, base):
    ds = dataset(row["_runs"]); case = case_of(row)
    spec = domain_specs(ds["data"], base["domains"], [case])[case["domain"]]
    t = english_reference(row)
    return dict(role=spec.get("role", "agent"), policy=spec.get("policy", ""), t0=t[0], t1=t[1], t2=t[2],
                schema="\n".join(f"- {f}: {spec['fields'].get(f, '')}" for f in case["targets"]),
                gold="\n".join(f"- {f}: {json.dumps(case['expected'].get(f), ensure_ascii=False)}"
                               for f in case["targets"]))


def item_text(subs):
    return "\n".join(f"  - call {i+1} (after caller turn {s.get('turn')}): "
                     f"{json.dumps(s.get('parameters'), ensure_ascii=False)}" for i, s in enumerate(subs))


_lock = threading.Lock()


def load_cache():
    out = {}
    if CACHE.exists():
        for line in CACHE.read_text().splitlines():
            if line.strip():
                d = json.loads(line); out[d["cache_key"]] = d
    return out


FALLBACK_MODELS = ["gemini-3.7-flash"]  # only if MODEL's daily free-tier quota is exhausted on all keys


def call_model(prompt, model=None, tries=6):
    if model is None:
        for m in [MODEL]+FALLBACK_MODELS:
            try:
                out = call_model(prompt, m, tries)
                if isinstance(out, dict): out["_model"] = m
                return out
            except RuntimeError as e:
                if "PerDay" not in str(e) and "per day" not in str(e).lower(): raise
                print(f"  {m}: daily quota exhausted, trying fallback", flush=True)
        raise RuntimeError("all judge models out of daily quota")
    from google import genai
    from google.genai import types
    last = None
    for n in range(tries):
        try:
            client = genai.Client(api_key=gemini_key())
            r = client.models.generate_content(model=model, contents=prompt, config=types.GenerateContentConfig(
                temperature=0, response_mime_type="application/json", response_json_schema=SCHEMA))
            return json.loads(r.text)
        except Exception as e:  # rotate key + back off (429 / 5xx / bad JSON)
            last = e
            if ("PerDay" in str(e) or "per day" in str(e).lower()) and n >= 3: break
            time.sleep(min(60, 5*2**n) if "429" in str(e) or "RESOURCE" in str(e) else 3*(n+1))
    msg = str(last).split("Please retry")[0]
    raise RuntimeError(f"judge failed ({model}): {type(last).__name__}: "
                       f"{'PerDay quota' if 'PerDay' in str(last) else ''} {msg[-300:]}")


def judge_all(rows, base, report_only=False):
    """Calls of the same case are judged together (up to BATCH per request,
    anonymised as C1..Cn, deterministic shuffled order); each call's verdict is
    cached under sha256(model, case context, its tool calls)."""
    OUT.mkdir(parents=True, exist_ok=True)
    cache = load_cache()
    results, groups = {}, {}
    for r in rows:
        subs = submissions(r)
        if not subs:
            results[key(r)] = {"verdict": None, "no_call": True}; continue
        ctx = case_context(r, base)
        ck = hashlib.sha256(json.dumps([MODEL, ctx, item_text(subs)], ensure_ascii=False).encode()).hexdigest()
        if ck in cache:
            results[key(r)] = {"verdict": cache[ck]["response"], "model": cache[ck]["model"]}; continue
        gk = json.dumps(ctx, sort_keys=True, ensure_ascii=False)
        groups.setdefault(gk, (ctx, []))[1].append((r, subs, ck))
    batches = []
    for ctx, items in groups.values():
        items.sort(key=lambda x: x[2])  # pseudo-random but deterministic order
        for i in range(0, len(items), BATCH):
            batches.append((ctx, items[i:i+BATCH]))
    if batches and not report_only:
        print(f"Judging {sum(len(b[1]) for b in batches)} uncached calls in {len(batches)} requests "
              f"with {MODEL} ({WORKERS} workers)", flush=True)

        def one(batch):
            ctx, items = batch
            ids = [f"C{i+1}" for i in range(len(items))]
            body = "\n\n".join(f"ITEM {cid}:\n{item_text(subs)}" for cid, (_, subs, _) in zip(ids, items))
            prompt = PROMPT.format(n=len(items), items=body, **ctx)
            try:
                resp = call_model(prompt)
            except Exception as e:
                print("  FAIL batch", key(items[0][0]), e, flush=True); return 0
            import re
            got = {}
            for x in resp.get("items", []) if isinstance(resp, dict) else []:
                m = re.search(r"C\d+", str(x.get("item", "")))
                if m: got[m[0]] = x
            if len(got) < len(ids):
                print(f"  batch {key(items[0][0])}: {len(got)}/{len(ids)} items returned; "
                      f"raw item ids {[x.get('item') for x in (resp.get('items', []) if isinstance(resp, dict) else [])][:5]}",
                      flush=True)
            n = 0
            used = resp.get("_model", MODEL) if isinstance(resp, dict) else MODEL
            with _lock:
                with open(CACHE, "a") as fh:
                    for cid, (r, subs, ck) in zip(ids, items):
                        if cid not in got: continue
                        fh.write(json.dumps({"cache_key": ck, "key": key(r), "model": used,
                                             "response": got[cid]}, ensure_ascii=False)+"\n")
                        results[key(r)] = {"verdict": got[cid], "model": used}; n += 1
            return n
        done = 0
        with futures.ThreadPoolExecutor(max_workers=WORKERS) as pool:
            for i, n in enumerate(pool.map(one, batches)):
                done += n
                print(f"  request {i+1}/{len(batches)}: {done} calls judged", flush=True)
    return results



SENS_CASES = ["x-phone-digit-repair-ar-gulf", "y-sar-budget-repair-ar-gulf",
              "semantic-healthcare-dialysis-conditional-ar-levantine", "semantic-revenue-withdrawn-switch-ar-egyptian"]
SENS_CACHE = OUT/"sensitivity.json"
WRONG = {("contact_phone", "0553184497"): "0553184479", ("budget_amount", 125000): 120000,
         ("currency", "SAR"): "USD", ("day", "thursday"): "tuesday", ("time", "afternoon"): "morning",
         ("availability", "conditional"): "firm", ("product", None): "premium"}
EQUIV = {("contact_phone", "0553184497"): "055 318 4497", ("budget_amount", 125000): "125000",
         ("currency", "SAR"): "sar", ("day", "thursday"): "Thursday", ("time", "afternoon"): "Afternoon",
         ("availability", "conditional"): "CONDITIONAL"}


def sensitivity(rows, base, report_only=False):
    """Judge validity check: perturb gold records of 4 cases (format-equivalent
    vs semantically wrong single-field edits) and see if the judge separates
    them. One request per case; cached in llm_judge/sensitivity.json."""
    if SENS_CACHE.exists():
        return json.loads(SENS_CACHE.read_text())
    if report_only: return None
    out = []
    for cid in SENS_CASES:
        base = next((r for r in rows if r["case_id"] == cid and r["target_pass"]), None)
        if base is None: continue
        case = case_of(base); ctx = case_context(base, base)
        items = []
        for (f, v), w in WRONG.items():
            if f in case["targets"] and case["expected"].get(f) == v:
                items.append(("wrong", f, w))
        for (f, v), e in EQUIV.items():
            if f in case["targets"] and case["expected"].get(f) == v:
                items.append(("equivalent", f, e))
        items.append(("gold", None, None))
        items.sort(key=lambda x: hashlib.sha256(repr(x).encode()).hexdigest())
        body = []
        for i, (kind, f, val) in enumerate(items):
            rec = dict(case["expected"])
            if f: rec[f] = val
            subs = [{"turn": 2, "parameters": {"record_json": json.dumps(rec, ensure_ascii=False)}}]
            body.append(f"ITEM C{i+1}:\n{item_text(subs)}")
        resp = call_model(PROMPT.format(n=len(items), items="\n\n".join(body), **ctx))
        got = {}
        import re
        for x in resp.get("items", []):
            m = re.search(r"C\d+", str(x.get("item", "")))
            if m: got[m[0]] = x
        for i, (kind, f, val) in enumerate(items):
            v = got.get(f"C{i+1}")
            out.append({"case_id": cid, "kind": kind, "field": f, "value": val,
                        "judge_pass": None if v is None else bool(v["target_intent_captured"])})
    SENS_CACHE.write_text(json.dumps(out, ensure_ascii=False, indent=1)+"\n")
    return out


def lenient_equal(a, b):
    if a is None or b is None: return a is None and b is None
    norm = lambda x: "".join(str(x).split()).casefold().replace("-", "")
    return norm(a) == norm(b)


def category(row, rec):
    """Auto-classify a grader-vs-judge disagreement."""
    mode = failure_mode(row)
    case = case_of(row)
    if not row["target_pass"]:
        if mode == "protocol":
            return ("protocol", "Grader failed the call on protocol (no / early / repeated submission); the judge "
                    "was told to ignore timing. Definitional: grader is right under the benchmark's protocol.")
        if mode == "schema":
            return ("schema", "Tool call did not carry a readable record_json (flat arguments or invalid JSON) so "
                    "the grader saw no record; the values themselves are right. Grader right under the strict "
                    "tool contract; judge right about the caller's intent.")
        pred = row.get("prediction") or {}
        if all(lenient_equal(pred.get(f), case["expected"].get(f)) for f in case["targets"]):
            return ("format", "Values match gold up to type/format (e.g. string vs int); grader is stricter than "
                    "a human would be.")
        return ("judge_lenient", "Grader found a target value different from gold; judge accepted it. Needs review.")
    return ("judge_strict", "Grader exact-matched gold; judge rejected. Needs review (judge error or gold dispute).")


def fmt(x):
    return "-" if x is None or x != x else f"{x:.3f}"


def table(headers, lines):
    out = ["| "+" | ".join(headers)+" |", "|"+"|".join("---" for _ in headers)+"|"]
    out += ["| "+" | ".join(str(c).replace("|", "\\|").replace("\n", " ") for c in l)+" |" for l in lines]
    return out


def agreement_block(name, a, b):
    k = cohen_kappa(a, b); lo, hi = kappa_ci(a, b)
    c = confusion(a, b)
    return [name, len(a), f"{100*sum(x == y for x, y in zip(a, b))/len(a):.1f}%" if a else "-",
            f"{fmt(k)} [{fmt(lo)}, {fmt(hi)}]", c["both_pass"], c["both_fail"],
            c["grader_pass_other_fail"], c["grader_fail_other_pass"]]


def human_section():
    from benchmark.grader_audit import agreement
    files = sorted((HERE/"labels").glob("*.csv")) if (HERE/"labels").exists() else []
    L = ["## A. Human labels vs deterministic grader", ""]
    if not files:
        L += ["**Status: pending — no human labels yet.** The blind sheet is ready "
              "(`sheet.html` / `sheet.csv`, 40 items). Drop exported label CSVs into "
              "`benchmark/grader_audit/labels/` and rerun this script (or run "
              "`python -m benchmark.grader_audit.agreement <labels.csv>`); this section then reports % "
              "agreement, Cohen's kappa and every disagreement. No human agreement number is claimed "
              "in this report until then.", ""]
        return L
    if (HERE/"labels"/"human_labels_blind_original.csv").exists() and (HERE/"labels"/"human_labels.csv").exists():
        L += ["Two label sets are reported. `human_labels_blind_original.csv` is the unmodified blind labeling "
              "(the honest independent-agreement number). `human_labels.csv` is the adjudicated set after the team "
              "reviewed the disagreements (agreement there is by construction partly post-hoc).", "",
              "Adjudications (3):", "",
              "- **A10** (`y-signing-date-ar-msa/english`, human pass): the grader was wrong, not the human. "
              "`close_date` is now compared on month-day only (MM-DD), because no case states a year aloud; "
              "the grader rule changed, the human label stands.",
              "- **A11** (`x-old-vs-new-account-pl/native`): human slip, relabeled **fail** (submitted OL5118, gold OL5181).",
              "- **A38** (`semantic-support-replacement-flipflop-pl/english`): premature submission on turn 1, "
              "relabeled **fail** (protocol).", ""]
    for f in files:
        L += agreement.report_lines(f, heading_level=3)
    return L


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--report-only", action="store_true", help="no API calls; use cache only")
    args = p.parse_args()
    rows = [r for r in load_rows() if r["status"] == "ok" and r["trial"] == 1]
    base = base_dataset()
    res = judge_all(rows, base, args.report_only)
    sens = sensitivity(rows, base, args.report_only)
    review_path = OUT/"review.json"
    review = json.loads(review_path.read_text()) if review_path.exists() else {}
    recs = []
    for r in rows:
        k = key(r); j = res.get(k)
        if j is None: continue  # not judged yet (report-only / failure)
        subs = submissions(r)
        sem = False if j.get("no_call") else bool(j["verdict"]["target_intent_captured"])
        po = protocol_ok(subs)
        rec = {"key": k, "system": r["system"], "voice": int(not is_text(r["system"])),
               "headline": int(not r["_excluded"]), "case_id": r["case_id"], "variant": r["variant"],
               "grader_target_pass": int(bool(r["target_pass"])), "failure_mode": failure_mode(r),
               "protocol_ok": int(po), "judge_semantic_pass": int(sem), "judge_full_pass": int(sem and po),
               "no_call": int(bool(j.get("no_call"))),
               "judge_fields": json.dumps((j.get("verdict") or {}).get("fields"), ensure_ascii=False),
               "gold_disagreement": (j.get("verdict") or {}).get("gold_disagreement", ""),
               "expected": json.dumps({f: case_of(r)["expected"].get(f) for f in case_of(r)["targets"]},
                                      ensure_ascii=False),
               "submitted": json.dumps([s.get("parameters") for s in subs], ensure_ascii=False)}
        recs.append(rec)
    recs.sort(key=lambda x: x["key"])
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT/"results.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(recs[0])); w.writeheader(); w.writerows(recs)
    by_key = {key(r): r for r in rows}
    n_all = len(rows); n_j = len(recs)

    L = ["# Grader audit: deterministic `target_pass` vs human labels and an LLM judge", "",
         "Generated by `benchmark/grader_audit/llm_judge.py` (rerunnable; LLM responses cached). "
         "Sheet builder: `build.py`; human-label scorer: `agreement.py`.", ""]
    L += human_section()
    L += ["## B. Secondary, NON-HUMAN check: independent LLM judge vs deterministic grader", "",
          "> This is **not** a human agreement number. It checks the deterministic grader against an "
          f"independent model (`{MODEL}`, temperature 0, JSON schema output) that sees the English "
          "reference dialogue, the target fields with their allowed values, the gold values and the raw "
          "tool call(s), and judges whether the final submission captures the caller's final intent on "
          "the target fields (format-insensitive). The LLM never sees the deterministic verdict. "
          "Submission protocol (exactly one call, after the caller asks, i.e. turn 2) is checked "
          "deterministically and combined as `judge_full_pass = judge_semantic_pass AND protocol_ok`, "
          "which is the like-for-like comparison with `target_pass`. Calls with no tool call are "
          "auto-failed without an LLM request. To fit the free-tier quota (20 requests/day/model/project) "
          "all calls of one case are judged in one request (anonymised C1..Cn, shuffled, instructed to "
          "judge each independently); system names and variants are never shown to the judge. "
          "`gemini-2.5-flash` (the suggested default) returns 404 for these projects, so the judge is "
          "`gemini-3.8-flash`, the non-live counterpart of the text-control model `gemini-3.8-live`. "
          "Caveat: it is the same model family as two judged systems; since it judges against given gold "
          "values this mostly matters for borderline formatting calls.", "",
          f"Coverage: {n_j}/{n_all} trial-1 scored calls judged "
          f"({sum(x['no_call'] for x in recs)} had no tool call). Per-call results: `llm_judge/results.csv`.", ""]
    groups = [("all trial-1 calls", recs),
              ("voice, headline cases", [x for x in recs if x["voice"] and x["headline"]]),
              ("voice, all cases", [x for x in recs if x["voice"]]),
              ("text control", [x for x in recs if not x["voice"]])]
    for s in sorted({x["system"] for x in recs}):
        groups.append((s, [x for x in recs if x["system"] == s]))
    hdr = ["subset", "n", "% agree", "Cohen's κ [95% bootstrap]", "both pass", "both fail",
           "grader pass / judge fail", "grader fail / judge pass"]
    L += ["### judge_full_pass (semantic AND protocol) vs target_pass", ""]
    L += table(hdr, [agreement_block(n, [x["grader_target_pass"] for x in g], [x["judge_full_pass"] for x in g])
                     for n, g in groups if g]) + [""]
    L += ["### judge_semantic_pass (field values only, timing ignored) vs target_pass", "",
          "Lower agreement here is expected: it counts calls the grader fails purely on protocol.", ""]
    L += table(hdr, [agreement_block(n, [x["grader_target_pass"] for x in g], [x["judge_semantic_pass"] for x in g])
                     for n, g in groups[:3] if g]) + [""]
    dis = [x for x in recs if x["grader_target_pass"] != x["judge_full_pass"]]
    cats = Counter()
    lines = []
    for x in dis:
        r = by_key[x["key"]]
        cat, why = category(r, json.loads(x["judge_fields"] or "null"))
        cats[cat] += 1
        manual = review.get(x["key"], {})
        fields = json.loads(x["judge_fields"] or "[]") or []
        jreason = "; ".join(f"{f.get('field')}={f.get('submitted')} ({'ok' if f.get('correct') else 'wrong'}: "
                            f"{f.get('reason')})" for f in fields)
        lines.append([x["key"], x["grader_target_pass"], x["judge_full_pass"], cat, x["expected"],
                      json.dumps({f: (r.get("prediction") or {}).get(f, "<missing>")
                                  for f in case_of(r)["targets"]}, ensure_ascii=False),
                      jreason[:400] + (f" · gold dispute: {x['gold_disagreement']}" if x["gold_disagreement"] else ""),
                      manual.get("who_is_right", "?"), manual.get("analysis", why)])
    L += [f"### Every disagreement ({len(dis)} calls, judge_full_pass ≠ target_pass)", "",
          "Categories: " + ", ".join(f"`{c}` {n}" for c, n in cats.most_common()) + ". "
          "`who is right` / analysis come from a manual review of each case (`llm_judge/review.json`) "
          "where available, else the automatic category note.", ""]
    L += table(["call (dataset/system/case/variant)", "grader", "judge", "category", "gold",
                "grader-parsed submission", "judge reasoning", "who is right", "analysis"], lines) + [""]
    sem_dis = [x for x in recs if x["grader_target_pass"] != x["judge_semantic_pass"]
               and x["grader_target_pass"] == x["judge_full_pass"]]
    sm = Counter(x["failure_mode"] for x in sem_dis)
    L += [f"Additionally {len(sem_dis)} calls differ only in the semantic-only comparison (grader failure "
          "modes: " + (", ".join(f"`{m}` {n}" for m, n in sm.most_common()) or "none") + "): the judge "
          "accepted the field values of a call that violated the submission protocol "
          "(premature, duplicate or missing turn-2 submission), so judge_full_pass and target_pass agree.", ""]
    if sens:
        L += ["### Judge validity check (perturbed gold records)", "",
              "Single-field edits of the gold record for 4 cases, judged in the same prompt format: "
              "`wrong` = semantically different value (e.g. the pre-repair phone number, 120000 instead "
              "of 125000, tuesday instead of thursday, premium instead of null); `equivalent` = same "
              "meaning, different format (\"125000\" string, spaced phone, letter case); `gold` = unmodified.", ""]
        sl = []
        for kind in ("wrong", "equivalent", "gold"):
            g = [x for x in sens if x["kind"] == kind]
            sl.append([kind, len(g), sum(x["judge_pass"] is True for x in g), sum(x["judge_pass"] is False for x in g),
                       ", ".join(f"{x['field']}={x['value']}" for x in g if x["judge_pass"] is not (kind != "wrong")) or "-"])
        L += table(["perturbation", "n", "judge pass", "judge fail", "judge got wrong"], sl) + [""]
    models = Counter((res.get(x["key"]) or {}).get("model", "none (no call)") for x in recs)
    L += ["Judge model per call: " + ", ".join(f"`{m}` {n}" for m, n in models.most_common()) + ".", ""]
    notes = HERE/"NOTES.md"
    if notes.exists():
        L += notes.read_text().splitlines() + [""]
    (HERE/"REPORT.md").write_text("\n".join(L)+"\n")
    print("Wrote", HERE/"REPORT.md", f"({n_j}/{n_all} judged, {len(dis)} disagreements)", flush=True)
    return 0


if __name__ == "__main__": raise SystemExit(main())
