"""Deterministic paired analysis and publication of actual full-experiment results."""
import argparse
import collections
import json
import random
import re
from pathlib import Path

from benchmark.run import dataset
from benchmark.targets import TARGETS
from benchmark.measurement_audit import audit
from benchmark.full_run import report, dump
from benchmark.revenue.eval import sha

ROOT=Path(__file__).resolve().parent
VARIANTS=("english","mixed")


def template_family(case_id):
    # Four sales scripts intentionally repeated across three languages.
    m=re.fullmatch(r"revenue-(?:ar|fr|pl)-en-(capture|correction|conditional|conflict)",case_id)
    return "revenue-"+m[1] if m else case_id


def paired(rows):
    groups=collections.defaultdict(dict)
    for r in rows:
        if r["status"]=="ok":
            key=r["case_id"]
            if r["variant"] in groups[key]: raise ValueError(f"Duplicate completed condition: {key}")
            groups[key][r["variant"]]=r
    return [p for p in groups.values() if set(p)==set(VARIANTS)]


def paired_details(rows):
    pairs=paired(rows)
    groups=collections.defaultdict(list)
    for p in pairs:
        groups[template_family(p["english"]["case_id"])].append(
            p["english"]["target_score"]-p["mixed"]["target_score"])
    family_means=[sum(v)/len(v) for v in groups.values()]
    macro=sum(family_means)/len(family_means) if family_means else None
    rng=random.Random(20261205)
    boots=sorted(sum(rng.choices(family_means,k=len(family_means)))/len(family_means) for _ in range(5000)) if family_means else []
    return {"complete_pairs":len(pairs),"template_families":len(groups),
            "english_pass_mixed_fail":sum(p["english"]["target_pass"] and not p["mixed"]["target_pass"] for p in pairs),
            "english_fail_mixed_pass":sum(not p["english"]["target_pass"] and p["mixed"]["target_pass"] for p in pairs),
            "both_pass":sum(p["english"]["target_pass"] and p["mixed"]["target_pass"] for p in pairs),
            "both_fail":sum(not p["english"]["target_pass"] and not p["mixed"]["target_pass"] for p in pairs),
            "template_macro_target_drop":macro,
            "template_bootstrap_95_interval":[boots[124],boots[4874]] if boots else None,
            "interval_note":"Descriptive cluster-bootstrap sensitivity interval, not population inference."}


def compact_trace(path):
    rows=[]
    if not path.exists(): return rows
    for r in json.loads(path.read_text()):
        e=r["event"]; kind=e.get("type")
        if kind=="user_transcript": payload=e["user_transcription_event"]["user_transcript"]
        elif kind=="agent_response": payload=e["agent_response_event"]["agent_response"]
        elif kind=="client_tool_call": payload=e["client_tool_call"]["parameters"]
        elif kind in ("interruption","replay_completion_fallback","replay_audio_drained"):
            payload={k:v for k,v in e.items() if k!="type"} or None
        else: continue
        rows.append({"turn":r["turn"],"type":kind,"payload":payload})
    return rows


def analyze(out,publish):
    manifest=json.loads((out/"manifest.json").read_text())
    rows=json.loads((out/"runs.json").read_text())
    gold={c["id"]:c for c in dataset()["cases"]}
    if manifest["dataset_sha256"]!=sha((ROOT/"dataset.json").read_bytes()):
        raise ValueError("Dataset hash differs")
    if manifest["target_sha256"]!=sha((ROOT/"targets.py").read_bytes()):
        raise ValueError("Target annotations differ")
    if len({(r["case_id"],r["variant"]) for r in rows})!=len(rows): raise ValueError("Duplicate rows")
    for r in rows:
        if r["case_id"] not in manifest["cases"]: raise ValueError("Unexpected case")
        if r["status"]=="ok":
            if r["expected"]!=gold[r["case_id"]]["expected"]: raise ValueError("Reference mismatch")
            r["trace"]=compact_trace(out/r["trace_file"])
            r.pop("trace_file",None)
    summary=report(rows)
    details=paired_details(rows)
    offline=json.loads((out/"scribe.json").read_text()) if (out/"scribe.json").exists() else None
    result={"scope":"Single-run controlled synthetic speech evaluation; reference labels are draft.",
            "manifest":manifest,"summary":summary,"paired_details":details,"measurement_audit":audit(rows),"runs":rows}
    publish.mkdir(parents=True,exist_ok=True)
    dump(publish/"results.json",result)
    if offline: dump(publish/"scribe.json",offline)
    markdown=render_report(result,offline)
    (publish/"REPORT.md").write_text(markdown)
    return result


def pct(x):
    return "—" if x is None else f"{x*100:.1f}%"


def delta(x):
    return "—" if x is None else f"{x*100:+.1f} pp"


def render_report(result,offline):
    s=result["summary"]; m=result["manifest"]; pd=result["paired_details"]
    total=len(m["cases"])*2
    rows=result["runs"]; ok=sum(r["status"]=="ok" for r in rows)
    t=s["switch_targets"]; strict=s["overall"]
    lines=["# Polyglot — full ElevenLabs experiment","",
        f"**{ok}/{total} completed live voice calls; {t['complete_pairs']}/{len(m['cases'])} complete matched pairs.**",
        "", "Controlled synthetic audio, one run per condition; exact reference fields and actual tool submissions.",
        "The dataset and target annotations were frozen before execution. Technical attempts are recorded, not scored as semantic failures.",
        "", "## Overall results (complete matched pairs only)","",
        "| Metric | English | Multilingual | English − mixed |",
        "|---|---:|---:|---:|"]
    for label,key,source in [
        ("Switch-target correctness","target_score",t),("All switch targets correct","target_pass",t),
        ("Correct next action","action_correct",t),("Strict full handoff","all_pass",strict),
        ("Raw field correctness","raw_score",strict),("Critical-gated fidelity","gated_score",strict)]:
        a,b=[source["conditions"][v][key] for v in VARIANTS]
        lines.append(f"| {label} | {pct(a)} | {pct(b)} | {delta(a-b if a is not None and b is not None else None)} |")
    a=result["measurement_audit"]
    lines.extend(["","## Measurement validity (post-hoc sensitivity, not primary results)","",
        "Speech does not uniquely determine the spelling of an unspelled name. State labels can overlap without an explicit classification rubric. The original grades are unchanged. The following globally defined exclusions apply to both conditions, irrespective of observed success.",
        "", "| Target metric | Complete pairs with retained fields | English | Mixed | English − mixed |",
        "|---|---:|---:|---:|---:|"])
    for label,key in [("Original frozen targets","strict_targets"),
        ("Exclude non-null person-name fields","without_positive_person_names"),
        ("Also exclude non-null state labels","without_positive_names_or_state_labels")]:
        r=a[key]; x,y=r["means"]["english"],r["means"]["mixed"]
        lines.append(f"| {label} | {r['n']} | {pct(x)} | {pct(y)} | {delta(r['english_minus_mixed'])} |")
    lines.extend(["", "These are descriptive sensitivity analyses, not revised benchmark scores. Exclusions change the estimand. Compare decision correctness and transcripts; do not infer language superiority from a small difference on one synthetic speaker. See measurement_audit in results.json for omitted fields and paired disagreements."])
    lines.extend(["","## Paired breakdown","",
        "| Slice | Complete pairs | English target | Mixed target | Drop |","|---|---:|---:|---:|---:|"])
    for group in ("domain","language_pair","phenomenon"):
        for k,v in s["switch_targets_by_"+group].items():
            a,b=[v["conditions"][x]["target_score"] for x in VARIANTS]
            lines.append(f"| {group}: {k} | {v['complete_pairs']} | {pct(a)} | {pct(b)} | {delta(v['paired_target_drop'])} |")
    lines.extend(["","## Paired transitions","",
        f"- English passes, mixed fails: {pd['english_pass_mixed_fail']}",
        f"- English fails, mixed passes: {pd['english_fail_mixed_pass']}",
        f"- Both pass: {pd['both_pass']}; both fail: {pd['both_fail']}",
        f"- Template-family macro drop: {delta(pd['template_macro_target_drop'])} across {pd['template_families']} families.",
        "- Repeated revenue templates are clustered by underlying scenario; bootstrap interval is descriptive only.",
        "", "## ASR diagnostic","",
        "| Configuration | English switch-turn WER | Mixed switch-turn WER |","|---|---:|---:|"])
    live=s["live_asr_switch_turn"]
    lines.append(f"| Live agent ASR | {pct(live['english']['mean_surface_wer'])} (n={live['english']['n']}) | {pct(live['mixed']['mean_surface_wer'])} (n={live['mixed']['n']}) |")
    if offline:
        lines.append(f"| Standalone Scribe v2 | {pct(offline['mean_surface_wer']['english'])} | {pct(offline['mean_surface_wer']['mixed'])} |")
    lines.extend(["","Surface WER is not semantic fidelity; spelling and numeral representations can inflate it. The two configurations differ beyond model identity.",
        "", "## Case-level results (all attempted conditions)","",
        "| Case | English target | Mixed target | English action | Mixed action |","|---|---:|---:|---:|---:|"])
    idx={(r["case_id"],r["variant"]):r for r in rows}
    def cell(c,v,metric):
        r=idx.get((c,v))
        return pct(r[metric]) if r and r["status"]=="ok" else "Not scored"
    for c in m["cases"]:
        lines.append(f"| {c} | {cell(c,'english','target_score')} | {cell(c,'mixed','target_score')} | {cell(c,'english','action_correct')} | {cell(c,'mixed','action_correct')} |")
    lines.extend(["","## Reproducibility and limits","",
        f"- Technical attempts (including retries): {s['technical_attempts']}.",
        "- No real external records were modified; the client tool submits structured simulated handoffs.",
        "- These are matched synthetic utterances from one TTS voice and one agent configuration; no population or model-ranking claims.",
        "- Native-speaker review, explicit spelling of identity-critical names, diverse accents and adaptive clarification are next validation steps.",
        "- See [results.json](results.json) for expected and actual records, exact target checks, ASR transcripts and agent tool traces.",
        ""])
    return "\n".join(lines)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--experiment",type=Path,default=ROOT/"full_experiment")
    p.add_argument("--publish",type=Path,default=ROOT/"full_results")
    a=p.parse_args(); result=analyze(a.experiment,a.publish); print(result["paired_details"])
