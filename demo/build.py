#!/usr/bin/env python3
"""Build demo/index.html for the Polyglot benchmark from the result files on disk.

Every number and example on the page is read from benchmark result files at build
time; nothing is hard-coded. Missing inputs are skipped. Re-run any time:

    python demo/build.py
"""
import hashlib
import html
import json
import os
import sys
from pathlib import Path

DEMO = Path(__file__).resolve().parent
REPO = DEMO.parent
BENCH = REPO/"benchmark"
VARIANTS = ("english", "mixed", "intra", "native")
TURNS = ("setup", "critical", "finish")
DATASETS = [  # key, label, dataset dir, raw runs dir, curated results dir
    ("exact", "Exact spoken values", BENCH/"tasks"/"exact", BENCH/"runs"/"exact", BENCH/"results"/"exact"),
    ("semantic", "Semantic", BENCH/"tasks"/"semantic", BENCH/"runs"/"semantic", BENCH/"results"/"semantic"),
]
MISSING = []


def load(path):
    try:
        return json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return None


def rel(path):
    return os.path.relpath(path, DEMO).replace(os.sep, "/")


def media(path):
    """Relative URL if the file exists, else None (and remember it as missing)."""
    path = Path(path)
    if path.is_file():
        return rel(path)
    MISSING.append(str(path.relative_to(REPO)))
    return None


def is_text(system):
    return system.startswith("text-control")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest() if Path(path).is_file() else None


def rows_of(blob):
    if isinstance(blob, list):
        return blob
    if isinstance(blob, dict):
        return blob.get("rows") or blob.get("calls") or []
    return []


def collect_calls(runs, results):
    calls = {}
    for p in sorted(runs.glob("*/calls/*/*/score.json")) if runs.is_dir() else []:
        r = load(p)
        if r:
            calls[(p.parts[-5], r.get("case_id", p.parts[-3]), r.get("variant", p.parts[-2]))] = r
    for r in rows_of(load(results/"results.json")):  # curated copy fills gaps (raw runs are gitignored)
        k = (r.get("system"), r.get("case_id"), r.get("variant"))
        if None not in k and k not in calls:
            calls[k] = r
    return calls


def heard(r):
    ut = r.get("user_transcripts") or {}
    return ut.get("1") or r.get("switch_transcript")


def agent_audio(results, runs, system, case, variant):
    if is_text(system):
        return None
    for p in (results/"agent_audio"/system/case/f"{variant}.wav",
              runs/system/"calls"/case/variant/"agent.wav"):
        if p.is_file():
            return rel(p)
    return None


def turn_texts(data, case, variant, manifest):
    if variant == "native":
        n = case.get("native") or {}
        texts = [n.get("setup"), n.get("switch"), n.get("finish")]
    else:
        texts = [case.get("setup"), (case.get("switch") or {}).get(variant), data.get("finish")]
    for i in range(3):  # prefer the exact text that was synthesized
        ref = manifest.get((case["id"], variant, i))
        if ref:
            texts[i] = ref
    return texts


def build_dataset(key, label, ddir, runs, results):
    data = load(ddir/"cases.json")
    if not data:
        return None
    audio = ddir/"audio"
    manifest = {(m.get("case_id"), m.get("variant"), m.get("turn")): m.get("reference")
                for m in (load(audio/"manifest.json") or []) if isinstance(m, dict)}
    calls = collect_calls(runs, results)
    systems = sorted({k[0] for k in calls}, key=lambda s: (is_text(s), s))
    cases, shared_ok, shared_n = [], 0, 0
    for c in data.get("cases", []):
        cid = c["id"]
        shared = [sha(audio/cid/v/f"{i}.wav") for i in (0, 2) for v in ("english", "mixed", "intra")]
        if all(shared):
            shared_n += 1
            shared_ok += shared[0] == shared[1] == shared[2] and shared[3] == shared[4] == shared[5]
        conds = {}
        for v in VARIANTS:
            texts = turn_texts(data, c, v, manifest)
            conds[v] = {"turns": [{"label": TURNS[i], "text": texts[i],
                                   "audio": media(audio/cid/v/f"{i}.wav")} for i in range(3)],
                        "systems": {}}
            for s in systems:
                r = calls.get((s, cid, v))
                if not r:
                    continue
                targets = r.get("target_fields") or c.get("targets") or []
                pred, exp, checks = r.get("prediction") or {}, r.get("expected") or c.get("expected") or {}, r.get("checks") or {}
                conds[v]["systems"][s] = {
                    "status": r.get("status"), "target_pass": r.get("target_pass"),
                    "all_pass": r.get("all_pass"), "action_correct": r.get("action_correct"),
                    "heard": heard(r),
                    "reply": (r.get("agent_text") or {}).get("1"),
                    "fields": [{"field": f, "expected": exp.get(f), "submitted": pred.get(f),
                                "absent": f not in pred, "check": checks.get(f)} for f in targets],
                    "no_handoff": not pred,
                    "other_fail": sorted(f for f, v_ in checks.items() if v_ != "correct" and f not in targets),
                    "agent_audio": agent_audio(results, runs, s, cid, v)}
        cases.append({"id": cid, "domain": c.get("domain"), "language_pair": c.get("language_pair"),
                      "dialect": c.get("dialect"), "phenomena": c.get("phenomena", []),
                      "rationale": c.get("rationale"), "review_status": c.get("review_status"),
                      "targets": c.get("targets", []), "expected": c.get("expected", {}),
                      "conditions": conds})
    ids = [c["id"] for c in cases]
    board = []
    for s in systems:
        complete = [cid for cid in ids
                    if all((calls.get((s, cid, v)) or {}).get("status") == "ok" for v in VARIANTS)]
        attempted = sum(1 for cid in ids if any((s, cid, v) in calls for v in VARIANTS))
        tech = sum(1 for cid in ids for v in VARIANTS
                   if (s, cid, v) in calls and calls[(s, cid, v)].get("status") != "ok")
        board.append({"system": s, "text_only": is_text(s), "complete": len(complete),
                      "attempted": attempted, "technical": tech,
                      "pass": {v: sum(bool(calls[(s, cid, v)].get("target_pass")) for cid in complete)
                               for v in VARIANTS}})
    failures = []
    for c in cases:
        for v in VARIANTS:
            for s, r in c["conditions"][v]["systems"].items():
                if r["status"] == "ok" and r["target_pass"] is False:
                    failures.append({"system": s, "case": c["id"], "variant": v, "heard": r["heard"],
                                     "fields": [f for f in r["fields"] if f["check"] != "correct"] or r["fields"]})
    report = next((rel(p) for p in (results/"REPORT.md",) if p.is_file()), None)
    return {"key": key, "label": label, "version": data.get("version"), "note": data.get("note"),
            "variant_definitions": data.get("variant_definitions", {}), "n_cases": len(cases),
            "systems": systems, "scoreboard": board, "cases": cases, "failures": failures,
            "shared_audio": {"identical": shared_ok, "checked": shared_n}, "report": report}


def build_revenue():
    rdir, runs = BENCH/"results"/"crm", BENCH/"runs"/"crm"
    rows = {}
    for p in sorted(runs.glob("*/*/*/result.json")) if runs.is_dir() else []:
        r = load(p)
        if r:
            rows[(r.get("system", p.parts[-4]), r.get("case_id", p.parts[-3]), r.get("variant", p.parts[-2]))] = r
    for r in rows_of(load(rdir/"results.json")):
        k = (r.get("system"), r.get("case_id"), r.get("variant"))
        if None not in k and k not in rows:
            rows[k] = r
    if not rows:
        return None
    hard = load(BENCH/"tasks"/"semantic"/"cases.json") or {}
    cases = {c["id"]: c for c in hard.get("cases", [])}
    try:
        sys.path.insert(0, str(REPO))
        from benchmark.revenue_state import initial_state
    except Exception:  # pragma: no cover - fall back to the shape encoded in expected_state
        initial_state = None
    systems = sorted({k[0] for k in rows})
    board = []
    for s in systems:
        ok = [r for k, r in rows.items() if k[0] == s and r.get("status") == "ok"]
        board.append({"system": s, "calls": sum(1 for k in rows if k[0] == s),
                      "technical": sum(1 for k, r in rows.items() if k[0] == s and r.get("status") != "ok"),
                      "pass": {v: [sum(bool(r.get("all_pass")) for r in ok if r.get("variant") == v),
                                   sum(1 for r in ok if r.get("variant") == v)] for v in VARIANTS},
                      "failure_counts": _count(f for r in ok for f in r.get("failures") or [])})
    ok_rows = [r for r in rows.values() if r.get("status") == "ok"]
    order = lambda r: (r.get("all_pass") is not False, r.get("system"), r.get("case_id"),
                       VARIANTS.index(r["variant"]) if r.get("variant") in VARIANTS else 9)
    showcase = None
    if ok_rows:
        r = sorted(ok_rows, key=order)[0]
        case = cases.get(r["case_id"], {})
        if initial_state and case:
            init = initial_state(case)
        else:
            init = None
        if case:
            texts = turn_texts(hard, case, r["variant"], {})
        else:
            texts = [None, None, None]
        showcase = {"system": r["system"], "case": r["case_id"], "variant": r["variant"],
                    "all_pass": r.get("all_pass"), "failures": r.get("failures") or [],
                    "checks": r.get("checks"), "initial_state": init,
                    "expected_state": r.get("expected_state"), "final_state": r.get("final_state"),
                    "trace": [{k: t.get(k) for k in ("turn", "tool_name", "arguments", "error")}
                              for t in r.get("trace") or []],
                    "correction_text": texts[1],
                    "correction_audio": media(BENCH/"tasks"/"semantic"/"audio"/r["case_id"]/r["variant"]/"1.wav"),
                    "heard": heard(r), "agent_text": r.get("agent_text")}
    return {"systems": systems, "scoreboard": board, "showcase": showcase, "n_rows": len(rows),
            "cases": sorted({k[1] for k in rows}),
            "report": rel(rdir/"REPORT.md") if (rdir/"REPORT.md").is_file() else None}


def _count(items):
    out = {}
    for i in items:
        out[i] = out.get(i, 0) + 1
    return dict(sorted(out.items()))


def links():
    cand = [("WRITEUP", REPO/"WRITEUP.md"), ("Related work", REPO/"docs"/"related-work.md"),
            ("Frozen baseline report", BENCH/"full_results"/"REPORT.md"),
            ("Semantic report", BENCH/"results"/"semantic"/"REPORT.md"),
            ("Exact report", BENCH/"results"/"exact"/"REPORT.md"),
            ("Revenue CRM report", BENCH/"results"/"crm"/"REPORT.md")]
    return [{"label": l, "href": rel(p)} for l, p in cand if p.is_file()]


CSS = """
:root{--ok:#137333;--okbg:#e6f4ea;--bad:#b3261e;--badbg:#fce8e6;--mute:#5f6368;--line:#dadce0}
*{box-sizing:border-box}body{font:15px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;margin:0;color:#202124;background:#fafafa}
main{max-width:1280px;margin:0 auto;padding:24px}h1{font-size:26px;margin:0 0 8px}h2{margin:36px 0 10px;border-bottom:2px solid #202124;padding-bottom:4px}
h3{margin:18px 0 6px}section{margin-bottom:12px}.mute{color:var(--mute)}.small{font-size:13px}
table{border-collapse:collapse;background:#fff;margin:8px 0}th,td{border:1px solid var(--line);padding:5px 9px;text-align:left;vertical-align:top}
th{background:#f1f3f4}td.num{text-align:center;font-variant-numeric:tabular-nums}
.badge{display:inline-block;padding:1px 7px;border-radius:10px;font-size:12px;font-weight:600}
.pass{background:var(--okbg);color:var(--ok)}.fail{background:var(--badbg);color:var(--bad)}.na{background:#eee;color:var(--mute)}
.grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px}.card{background:#fff;border:1px solid var(--line);border-radius:8px;padding:10px}
.card.bad{border-color:var(--bad);box-shadow:0 0 0 1px var(--bad) inset}.turn{margin:6px 0 10px}.turn .t{font-size:14px}
.sys{border-top:1px dashed var(--line);margin-top:8px;padding-top:6px}audio{width:100%;height:30px}
select{font-size:15px;padding:4px}pre{background:#f6f8fa;border:1px solid var(--line);padding:8px;overflow:auto;font-size:12px;max-height:340px}
.cols2{display:grid;grid-template-columns:1fr 1fr;gap:10px}.cols3{display:grid;grid-template-columns:1fr 1fr 1fr;gap:10px}
td.bad,span.bad{color:var(--bad);font-weight:600}.chip{display:inline-block;background:#e8eaed;border-radius:4px;padding:0 6px;margin:1px;font-size:12px}
@media(max-width:900px){.grid,.cols2,.cols3{grid-template-columns:1fr}}
footer{margin-top:40px;border-top:1px solid var(--line);padding-top:12px}
"""

JS = r"""
const D=JSON.parse(document.getElementById('data').textContent);
const V=['english','mixed','intra','native'];
const e=s=>s==null?'':String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const sub=f=>f.absent?'(not submitted: '+(f.check||'missing')+')':fmt(f.submitted);
const fmt=v=>v===null?'null':v===undefined?'—':typeof v==='object'?JSON.stringify(v):String(v);
const badge=(ok,t)=>ok===true?`<span class="badge pass">${t||'PASS'}</span>`:ok===false?`<span class="badge fail">${t||'FAIL'}</span>`:`<span class="badge na">${t||'n/a'}</span>`;
const sysLabel=s=>s.startsWith('text-control')?`${e(s)} <span class="mute small">(text diagnostic, not voice)</span>`:e(s);
const au=p=>p?`<audio controls preload="none" src="${e(p)}"></audio>`:'<span class="mute small">audio missing</span>';
function scoreboards(){let h='';for(const d of D.datasets){h+=`<h3>${e(d.label)} <span class="mute small">(${e(d.version)}, ${d.n_cases} cases)</span></h3>`;
 if(d.note)h+=`<p class="small mute">${e(d.note)}</p>`;
 if(!d.scoreboard.length){h+='<p class="mute">No results yet.</p>';continue}
 h+='<table><tr><th>System</th>'+V.map(v=>`<th>${v}</th>`).join('')+'<th>Coverage</th></tr>';
 for(const r of d.scoreboard){const n=r.complete;h+=`<tr><td>${sysLabel(r.system)}</td>`+V.map(v=>{const k=r.pass[v];return `<td class="num ${n&&k<n?'bad':''}">${n?k+'/'+n:'—'}</td>`}).join('')+
  `<td class="small">${n}/${d.n_cases} cases with all 4 conditions ok${r.technical?`; ${r.technical} technical-failure call(s)`:''}${r.attempted<d.n_cases?`; ${r.attempted} case(s) attempted`:''}</td></tr>`}
 h+='</table>';if(d.report)h+=`<p class="small"><a href="${e(d.report)}">${e(d.label)} report</a></p>`}
 document.getElementById('scoreboard').innerHTML=h}
function fillCases(){const ds=D.datasets[+document.getElementById('ds').value];const sel=document.getElementById('case');
 sel.innerHTML=ds.cases.map((c,i)=>{const nf=ds.failures.filter(f=>f.case===c.id).length;return `<option value="${i}">${e(c.id)}${nf?` — ${nf} target failure(s)`:''}</option>`}).join('');showCase()}
function showCase(){const ds=D.datasets[+document.getElementById('ds').value];const c=ds.cases[+document.getElementById('case').value];if(!c)return;
 let h=`<p><b>${e(c.id)}</b> · domain <b>${e(c.domain)}</b> · ${e(c.language_pair)} · dialect <b>${e(c.dialect)}</b> · `+c.phenomena.map(p=>`<span class="chip">${e(p)}</span>`).join('')+
  `<br><span class="small">${e(c.rationale)}</span><br><span class="small mute">Target fields: ${c.targets.map(e).join(', ')} · ${e(c.review_status)}</span></p><div class="grid">`;
 for(const v of V){const cd=c.conditions[v];const bad=Object.values(cd.systems).some(s=>s.status==='ok'&&s.target_pass===false);
  h+=`<div class="card ${bad?'bad':''}"><h3 style="margin-top:0">${v}</h3><div class="small mute">${e(ds.variant_definitions[v]||'')}</div>`;
  for(const t of cd.turns)h+=`<div class="turn"><div class="small mute">${t.label}</div><div class="t">${e(t.text)}</div>${au(t.audio)}</div>`;
  for(const [s,r] of Object.entries(cd.systems)){h+=`<div class="sys"><div><b class="small">${sysLabel(s)}</b> ${r.status==='ok'?badge(r.target_pass,r.target_pass?'TARGET PASS':'TARGET FAIL'):badge(null,'status: '+e(r.status))}</div>`;
   if(r.no_handoff&&r.status==='ok')h+=`<div class="small bad">No handoff submitted (empty prediction).</div>`;
   if(r.heard)h+=`<div class="small"><span class="mute">heard (critical turn):</span> ${e(r.heard)}</div>`;
   h+='<table class="small"><tr><th>field</th><th>expected</th><th>submitted</th><th></th></tr>'+r.fields.map(f=>`<tr><td>${e(f.field)}</td><td>${e(fmt(f.expected))}</td><td class="${f.check!=='correct'?'bad':''}">${e(sub(f))}</td><td>${badge(f.check==='correct'?true:f.check?false:null,f.check==='correct'?'PASS':f.check?'FAIL':'n/a')}</td></tr>`).join('')+'</table>';
   if(r.other_fail.length)h+=`<div class="small"><span class="mute">non-target fields wrong:</span> <span class="bad">${r.other_fail.map(e).join(', ')}</span></div>`;
   if(r.reply)h+=`<div class="small"><span class="mute">agent reply:</span> ${e(r.reply)}</div>`;
   if(r.agent_audio)h+=`<div class="small mute">agent audio (whole call)</div>${au(r.agent_audio)}`;h+='</div>'}
  h+='</div>'}
 document.getElementById('explorer').innerHTML=h+'</div>'}
function failures(){let h='';for(const d of D.datasets){h+=`<h3>${e(d.label)} — ${d.failures.length} target failure(s)</h3>`;if(!d.failures.length){h+='<p class="mute">None recorded.</p>';continue}
 h+='<table class="small"><tr><th>system</th><th>case</th><th>condition</th><th>field: expected → submitted</th><th>heard on critical turn</th></tr>';
 for(const f of d.failures)h+=`<tr><td>${sysLabel(f.system)}</td><td>${e(f.case)}</td><td>${e(f.variant)}</td><td>${f.fields.map(x=>`${e(x.field)}: ${e(fmt(x.expected))} → <span class="bad">${e(sub(x))}</span>`).join('<br>')}</td><td>${e(f.heard||'')}</td></tr>`;
 h+='</table>'}document.getElementById('failures').innerHTML=h}
function revenue(){const R=D.revenue,el=document.getElementById('revenue');if(!R){el.innerHTML='<p class="mute">No revenue CRM results yet.</p>';return}
 let h=`<p class="small">${R.n_rows} call(s) on ${R.cases.length} revenue case(s). A call passes only if the final CRM state equals the gold state (right opportunity, fields, exactly one quote/follow-up, distractor accounts untouched, no premature tool calls).</p>`;
 h+='<table><tr><th>System</th>'+V.map(v=>`<th>${v}</th>`).join('')+'<th>Failure types</th></tr>';
 for(const r of R.scoreboard)h+=`<tr><td>${sysLabel(r.system)}</td>`+V.map(v=>{const [k,n]=r.pass[v];return `<td class="num ${n&&k<n?'bad':''}">${n?k+'/'+n:'—'}</td>`}).join('')+`<td class="small">${Object.entries(r.failure_counts).map(([k,n])=>`${e(k)} ×${n}`).join(', ')||'—'}${r.technical?`; ${r.technical} technical`:''}</td></tr>`;
 h+='</table>';const s=R.showcase;
 if(s){h+=`<h3>Example call: ${sysLabel(s.system)} · ${e(s.case)} · ${e(s.variant)} ${badge(s.all_pass,s.all_pass?'ALL PASS':'FAIL')}</h3>`;
  if(s.failures.length)h+=`<p>Failed checks: <span class="bad">${s.failures.map(e).join(', ')}</span></p>`;
  h+=`<p><span class="mute small">Spoken correction (turn 2):</span><br>${e(s.correction_text)}</p>${au(s.correction_audio)}`;
  if(s.heard)h+=`<p class="small"><span class="mute">agent heard:</span> ${e(s.heard)}</p>`;
  h+=`<h4>Tool-call trace</h4><table class="small"><tr><th>turn</th><th>tool</th><th>arguments</th><th>error</th></tr>${s.trace.map(t=>`<tr><td>${e(t.turn)}</td><td>${e(t.tool_name)}</td><td><code>${e(JSON.stringify(t.arguments))}</code></td><td>${e(t.error||'')}</td></tr>`).join('')||'<tr><td colspan=4 class="mute">no tool calls</td></tr>'}</table>`;
  h+=`<div class="cols3"><div><h4>Initial CRM state</h4><pre>${e(JSON.stringify(s.initial_state,null,1))}</pre></div><div><h4>Final state</h4><pre>${e(JSON.stringify(s.final_state,null,1))}</pre></div><div><h4>Gold state</h4><pre>${e(JSON.stringify(s.expected_state,null,1))}</pre></div></div>`;
  h+=`<h4>Checks</h4><pre>${e(JSON.stringify(s.checks,null,1))}</pre>`}
 if(R.report)h+=`<p class="small"><a href="${e(R.report)}">Revenue CRM report</a></p>`;el.innerHTML=h}
scoreboards();failures();revenue();
const ds=document.getElementById('ds');ds.innerHTML=D.datasets.map((d,i)=>`<option value="${i}">${e(d.label)}</option>`).join('');
ds.onchange=fillCases;document.getElementById('case').onchange=showCase;if(D.datasets.length)fillCases();
document.getElementById('links').innerHTML=D.links.map(l=>`<a href="${e(l.href)}">${e(l.label)}</a>`).join(' · ');
"""


def page(blob):
    shared = "; ".join(f"{d['label']}: {d['shared_audio']['identical']}/{d['shared_audio']['checked']} cases"
                       for d in blob["datasets"])
    data = json.dumps(blob, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Polyglot — voice-agent code-switching benchmark</title><style>{CSS}</style></head>
<body><main>
<h1>Polyglot — does a voice agent keep the meaning when the caller switches language?</h1>
<p>Each case is a short three-turn phone call (setup, a task-critical correction, "please submit"). The same call is
played in four conditions: <b>english</b> (all turns English), <b>mixed</b> (English setup and finish, the critical turn
fully in the other language), <b>intra</b> (English setup and finish, the critical turn switches language mid-utterance),
and <b>native</b> (every turn in the other language — a monolingual control that separates language difficulty from
switching). In english/mixed/intra the setup and finish audio files are byte-identical, so only the critical turn
differs (SHA-256 verified at build time — {html.escape(shared)}). The agent submits a structured handoff; we score the
<i>target fields</i> the critical turn changes.</p>
<p class="small mute">Built {html.escape(blob['built_from'])} from result files by <code>demo/build.py</code>; all numbers and examples below are read from those files.</p>

<h2>1. Scoreboard — target-field pass, k/n</h2>
<p class="small">n = cases where all four conditions ran with status ok for that system (so conditions are compared on the same cases). Red = below n.</p>
<div id="scoreboard"></div>

<h2>2. Case explorer</h2>
<p>Dataset <select id="ds"></select> Case <select id="case"></select></p>
<div id="explorer"></div>

<h2>3. Interesting failures (every target failure, computed)</h2>
<div id="failures"></div>

<h2>4. Revenue CRM slice — stateful tool use</h2>
<div id="revenue"></div>

<footer class="small"><p id="links"></p>
<p class="mute">Synthetic speech (ElevenLabs TTS); translations pending native-speaker review. text-control-* rows are a
non-voice diagnostic (the model gets text, not audio).</p></footer>
</main>
<script type="application/json" id="data">{data}</script>
<script>{JS}</script>
</body></html>
"""


def main():
    datasets = [d for d in (build_dataset(*spec) for spec in DATASETS) if d]
    blob = {"built_from": "benchmark/ result files", "datasets": datasets,
            "revenue": build_revenue(), "links": links()}
    (DEMO/"index.html").write_text(page(blob), encoding="utf-8")
    print(f"wrote {rel(DEMO/'index.html')} (relative to demo/)")
    for d in datasets:
        print(f"  {d['key']}: {d['n_cases']} cases, systems={d['systems']}, failures={len(d['failures'])}, "
              f"shared-audio identical {d['shared_audio']['identical']}/{d['shared_audio']['checked']}")
    r = blob["revenue"]
    print(f"  revenue: {r['n_rows'] if r else 0} rows")
    if MISSING:
        print(f"  missing caller audio files: {len(MISSING)}")
        for m in sorted(set(MISSING))[:20]:
            print("   -", m)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
