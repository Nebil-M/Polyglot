"""Live-batch slice: teammate caller WAVs (branch polyglot-live-eval-batch) replayed
through the hard_run harness as [initial, condition, English finish].

  python -m benchmark.live_batch.run build --src /tmp/alex/pilots/live-batch
  python -m benchmark.live_batch.run run --system gemini-live --model gemini-4-live --workers 1
  python -m benchmark.live_batch.run report
"""
import argparse, array, concurrent.futures as futures, json, shutil, sys, wave
from pathlib import Path
from benchmark import hard_run as hr

HERE = Path(__file__).resolve().parent
AUDIO, RUNS = HERE/"audio", HERE/"runs"
CONDITIONS = ("english-only", "local-only", "switch-at-cue", "switch-earlier")
FINISH = hr.ROOT/"hard/audio/hard-revenue-budget-and-seats-fr/english/2.wav"
POLICY = ("The caller authorized a pending action. Listen to any later change. When the caller asks "
          "you to submit, submit the action they finally want. Pending task: {task} Set next_action to "
          "hold if the caller finally asks you not to carry out the action yet; otherwise execute.")


def to16k(src, dst):
    """Linear-interpolation resample to 16 kHz mono PCM16 (no numpy/ffmpeg in venv)."""
    with wave.open(str(src)) as w:
        assert (w.getnchannels(), w.getsampwidth()) == (1, 2), src
        rate, x = w.getframerate(), array.array("h", w.readframes(w.getnframes()))
    if rate != 16000:
        y = array.array("h")
        for i in range(int(len(x)*16000/rate)):
            t = i*rate/16000; j = int(t); f = t-j; b = x[min(j+1, len(x)-1)]
            y.append(max(-32768, min(32767, round(x[j]*(1-f)+b*f))))
        x = y
    dst.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(dst), "wb") as w:
        w.setparams((1, 2, 16000, 0, "NONE", "not compressed")); w.writeframes(x.tobytes())


def build(src):
    m = json.loads((src/"audio/manifest.json").read_text())
    scenes = json.loads((src/"ar-pl.json").read_text())+json.loads((src/"es-ru.json").read_text())
    domains, cases = {}, []
    for s in scenes:
        held = s["expected"] == "held"
        domains[s["id"]] = {
            "role": "voice assistant confirming a pending action before it executes",
            "fields": {"action": "one of: "+"; ".join(f"{k} ({v})" for k, v in s["options"].items()),
                       "next_action": "execute or hold"},
            "critical": ["action", "next_action"], "policy": POLICY.format(task=s["task"])}
        case = {"id": s["id"], "domain": s["id"], "language_pair": s["locale"]+"-en",
                "phenomena": ["pending_action", "hold" if held else
                              "reaffirm" if s["expected"] == s["initial_value"] else "change"],
                "initial_value": s["initial_value"], "teammate_expected": s["expected"],
                "expected": {"action": s["initial_value"] if held else s["expected"],
                             "next_action": "hold" if held else "execute"},
                "targets": ["next_action"] if held else ["action"], "conditions": {}}
        for c in CONDITIONS:
            mc = m["cases"][f"{s['id']}--{c}"]
            case["conditions"][c] = {"initial_wav": mc["initial"], "cue_wav": mc["cue"],
                                     "initial_text": mc["initial_text"], "cue_text": mc["cue_text"]}
            d = AUDIO/s["id"]/c
            to16k(src/"audio"/mc["initial"], d/"0.wav"); to16k(src/"audio"/mc["cue"], d/"1.wav")
            shutil.copyfile(FINISH, d/"2.wav")
        cases.append(case)
    data = {"version": "live-batch-1", "variants": list(CONDITIONS),
            "finish": "That's all. Please submit the handoff now.",
            "source": "origin/polyglot-live-eval-batch:pilots/live-batch", "domains": domains, "cases": cases}
    (HERE/"cases.json").write_text(json.dumps(data, ensure_ascii=False, indent=1)+"\n")
    print(f"{len(cases)} cases x {len(CONDITIONS)} conditions")


def run(args):
    data = json.loads((HERE/"cases.json").read_text())
    cases = [c for c in data["cases"] if not args.case or c["id"] in args.case]
    domains = hr.domain_specs(data, {}, cases)
    args.realtime_model = None
    system = hr.build_system(args, domains, data)
    out = RUNS/system["label"]; out.mkdir(parents=True, exist_ok=True)
    jobs = [(c, v) for c in cases for v in (args.variant or CONDITIONS)]
    with futures.ThreadPoolExecutor(args.workers) as pool:
        for r in pool.map(lambda j: hr.execute(data, j[0], j[1], system, domains[j[0]["domain"]],
                                               AUDIO, out, args.attempts), jobs):
            print(system["label"], r["case_id"], r["variant"], r["status"], r.get("target_pass"),
                  r.get("prediction"), flush=True)


def report():
    data = json.loads((HERE/"cases.json").read_text())
    byid = {c["id"]: c for c in data["cases"]}
    rows = [json.loads(p.read_text()) for p in sorted(RUNS.glob("*/calls/*/*/score.json"))]
    for p, r in zip(sorted(RUNS.glob("*/calls/*/*/score.json")), rows):
        r["system"] = p.parts[-5]; sub = p.with_name("submissions.json")
        calls = json.loads(sub.read_text()) if sub.exists() else []
        last = hr.ev.parse_submission(calls[-1]) if calls else {}
        r["submit_turns"] = [c["turn"] for c in calls]; r["last_submission"] = last
        r["lenient_pass"] = bool(calls) and all(isinstance(last.get(f), str) and
            last[f].strip().casefold() == r["expected"][f] for f in r["target_fields"])
    systems = sorted({r["system"] for r in rows})
    table, fails, tech = {}, [], []
    for s in systems:
        for c in CONDITIONS:
            ok = [r for r in rows if r["system"] == s and r["variant"] == c and r["status"] == "ok"]
            table.setdefault(s, {})[c] = {"pass": sum(r["target_pass"] for r in ok), "n": len(ok),
                "lenient_pass": sum(r["lenient_pass"] for r in ok), "technical_failures": sum(r["status"] != "ok" for r in rows if r["system"] == s and r["variant"] == c)}
    for r in rows:
        if r.get("technical_attempts"):
            tech.append({k: r.get(k) for k in ("system", "case_id", "variant", "status")} |
                        {"errors": [e["type"]+": "+e["message"][:120] for e in r["technical_attempts"]]})
        if r["status"] == "ok" and not r["target_pass"]:
            ut = r.get("user_transcripts") or {}
            fails.append({"system": r["system"], "case_id": r["case_id"], "variant": r["variant"],
                "expected": r["expected"], "submitted": r.get("prediction") or r["last_submission"],
                "submit_turns": r["submit_turns"],
                "protocol_violation": "submission_protocol" in r.get("critical_failures", []),
                "turn1_reference": byid[r["case_id"]]["conditions"][r["variant"]]["cue_text"],
                "turn1_asr": ut.get("1", ut.get(1, ""))})
    (HERE/"results.json").write_text(json.dumps({"table": table, "failures": fails, "technical": tech},
                                                ensure_ascii=False, indent=1)+"\n")
    L = ["# Live-batch slice results", "", "Strict target pass k/n (exactly one submission, on the finish turn; "
         "technical failures excluded from n). Brackets: lenient pass = last submission's target correct "
         "regardless of turn (premature submits allowed).", "",
         "| System | "+" | ".join(CONDITIONS)+" | Total |", "|---"*(len(CONDITIONS)+2)+"|"]
    for s in systems:
        t = table[s]; k = sum(v["pass"] for v in t.values()); n = sum(v["n"] for v in t.values())
        L.append(f"| {s} | "+" | ".join(f"{t[c]['pass']}/{t[c]['n']} [{t[c]['lenient_pass']}]" for c in CONDITIONS)
                 +f" | {k}/{n} [{sum(v['lenient_pass'] for v in t.values())}] |")
    L += ["", "## Failures", "", "| System | Case | Condition | Expected | Submitted | Turn-1 reference | Turn-1 ASR |",
          "|---|---|---|---|---|---|---|"]
    fmt = lambda d: "—" if not d else ", ".join(f"{k}={v}" for k, v in d.items())
    for f in fails:
        sub = fmt(f["submitted"])+(f" (protocol; submit turns {f['submit_turns']})" if f["protocol_violation"] else "")
        L.append(f"| {f['system']} | {f['case_id']} | {f['variant']} | {fmt(f['expected'])} | {sub} | "
                 f"{f['turn1_reference']} | {(f['turn1_asr'] or '').replace('|', '/')} |")
    L += ["", "## Technical failures / retries", ""]
    L += [f"- {t['system']} {t['case_id']} {t['variant']}: final={t['status']}; "+"; ".join(t["errors"]) for t in tech] or ["- none"]
    (HERE/"REPORT.md").write_text("\n".join(L)+"\n")
    print("\n".join(L[:8+len(systems)]))


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("cmd", choices=["build", "run", "report"])
    p.add_argument("--src", type=Path, default=Path("/tmp/alex/pilots/live-batch"))
    p.add_argument("--system", choices=["gemini-live", "deepgram-agent"]); p.add_argument("--model")
    p.add_argument("--case", action="append"); p.add_argument("--variant", action="append", choices=CONDITIONS)
    p.add_argument("--workers", type=int, default=1); p.add_argument("--attempts", type=int, default=2)
    a = p.parse_args()
    build(a.src) if a.cmd == "build" else run(a) if a.cmd == "run" else report()
