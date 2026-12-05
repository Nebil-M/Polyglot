"""Build a blind human-labeling sheet to audit the deterministic grader.

Samples 40 scored trial-1 voice calls (headline cases), stratified across
system x variant x deterministic pass/fail (seed 0, ~half fails), and writes
  benchmark/grader_audit/sample.json  frozen item list (item_id -> call key; no verdicts)
  benchmark/grader_audit/sheet.csv    one row per item, human_pass/notes blank
  benchmark/grader_audit/sheet.html   self-contained labeling UI (localStorage + CSV export)
The deterministic verdict is never written to these files (blind). The sample
is frozen in sample.json once drawn; pass --resample to redraw from the
current runs.

    ../.polyglot-venv/bin/python -m benchmark.grader_audit.build [--resample]
"""
import argparse
import csv
import html
import json
import random
from collections import defaultdict

from benchmark.hard_run import domain_specs
from benchmark.run import dataset as v1_dataset
from benchmark.grader_audit.common import (HERE, TURN_NAMES, caller_audio, call_dir, case_of, dataset,
                                           english_reference, key, load_rows, reference_turn, rel,
                                           rows_by_key, scored, submissions)

N_ITEMS = 40
SEED = 0


def draw(population, n=N_ITEMS, seed=SEED):
    rng = random.Random(seed)
    fails = [r for r in population if not r["target_pass"]]
    n_fail = min(n//2, len(fails)); n_pass = n-n_fail
    picked = []
    for want, label in ((n_fail, False), (n_pass, True)):
        strata = defaultdict(list)
        for r in population:
            if bool(r["target_pass"]) == label:
                strata[(r["system"], r["variant"])].append(r)
        for v in strata.values():
            v.sort(key=key); rng.shuffle(v)
        order = sorted(strata); rng.shuffle(order)
        got = 0
        while got < want and any(strata.values()):
            for s in order:
                if got >= want: break
                if strata[s]:
                    picked.append(strata[s].pop()); got += 1
    rng.shuffle(picked)
    return picked


def item_payload(item_id, row, v1):
    ds = dataset(row["_runs"]); case = case_of(row)
    spec = domain_specs(ds["data"], v1["domains"], [case])[case["domain"]]
    turns = []
    for i in range(3):
        text, _ = reference_turn(row, i)
        a = caller_audio(row, i)
        turns.append({"name": TURN_NAMES[i], "text": text,
                      "audio": rel(a) if a.exists() else None,
                      "agent_text": (row.get("agent_text") or {}).get(str(i), "")})
    agent = call_dir(row)/"agent.wav"
    subs = submissions(row)
    parsed = []
    for s in subs:
        p = s.get("parameters") or {}
        rec = None
        if "record_json" in p:
            try: rec = json.loads(p["record_json"])
            except (ValueError, TypeError): rec = "<record_json is not valid JSON>"
        parsed.append({"after_turn": s.get("turn"), "tool": s.get("tool_name"),
                       "raw_parameters": p, "parsed_record": rec})
    return {
        "item_id": item_id, "domain": case["domain"], "language_pair": case["language_pair"],
        "dialect": case.get("dialect"), "variant": row["variant"], "case_id": case["id"],
        "phenomena": case.get("phenomena") or [], "role": spec.get("role"),
        "field_schema": spec.get("fields") or {},
        "target_fields": case["targets"],
        "expected_targets": {f: case["expected"].get(f) for f in case["targets"]},
        "expected_full": case["expected"],
        "english_reference": english_reference(row),
        "turns": turns, "agent_audio": rel(agent) if agent.exists() else None,
        "submissions": parsed,
    }


def write_csv(items, path):
    cols = ["item_id", "case_id", "variant", "language_pair", "domain", "target_fields",
            "expected_targets", "submitted_tool_calls", "caller_turn0", "caller_turn1", "caller_turn2",
            "english_reference", "caller_audio_dir", "agent_audio", "human_pass", "notes"]
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols); w.writeheader()
        for it in items:
            w.writerow({"item_id": it["item_id"], "case_id": it["case_id"], "variant": it["variant"],
                        "language_pair": it["language_pair"], "domain": it["domain"],
                        "target_fields": "|".join(it["target_fields"]),
                        "expected_targets": json.dumps(it["expected_targets"], ensure_ascii=False),
                        "submitted_tool_calls": json.dumps(
                            [{"after_turn": s["after_turn"], "parameters": s["raw_parameters"]}
                             for s in it["submissions"]], ensure_ascii=False),
                        "caller_turn0": it["turns"][0]["text"], "caller_turn1": it["turns"][1]["text"],
                        "caller_turn2": it["turns"][2]["text"],
                        "english_reference": " / ".join(it["english_reference"]),
                        "caller_audio_dir": (it["turns"][0]["audio"] or "").rsplit("/", 1)[0],
                        "agent_audio": it["agent_audio"] or "", "human_pass": "", "notes": ""})


HTML = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>Polyglot grader audit — blind labeling sheet</title>
<style>
body{font:14px/1.45 -apple-system,Segoe UI,Helvetica,Arial,sans-serif;margin:0;background:#f5f6f8;color:#1d1f24}
header{position:sticky;top:0;background:#1d2733;color:#fff;padding:10px 18px;z-index:5;display:flex;gap:14px;align-items:center;flex-wrap:wrap}
header button,header label{font-size:13px}
button{cursor:pointer;border:1px solid #889;border-radius:5px;padding:4px 10px;background:#fff}
main{max-width:1100px;margin:0 auto;padding:16px}
.card{background:#fff;border:1px solid #d8dbe2;border-radius:8px;margin:0 0 22px;padding:14px 18px}
.card.done{border-left:6px solid #2a9d55}.card.todo{border-left:6px solid #d9a400}
h2{margin:0 0 6px;font-size:17px}.meta{color:#555;font-size:12.5px}
table{border-collapse:collapse;width:100%;margin:6px 0}td,th{border:1px solid #e1e3e8;padding:5px 7px;vertical-align:top;text-align:left}
th{background:#f0f2f5;font-weight:600;width:150px}
.script{font-size:15px}.crit{background:#fff8e1}
pre{white-space:pre-wrap;word-break:break-word;margin:0;font-size:12.5px;background:#f7f7f9;padding:6px;border-radius:4px}
.gold{background:#e9f7ef}.sub{background:#eef3ff}
.label{display:flex;gap:18px;align-items:flex-start;margin-top:8px;padding:8px;background:#fafafa;border-radius:6px}
textarea{width:100%;min-height:42px}
.instr{background:#fff;border:1px solid #d8dbe2;border-radius:8px;padding:10px 18px;margin-bottom:18px}
audio{height:30px;vertical-align:middle;max-width:320px}
.hl{font-weight:700}
</style></head><body>
<header><b>Polyglot grader audit</b><span id="progress"></span>
<label>Labeler <input id="labeler" size="10"></label>
<button onclick="exportCSV()">Export labels CSV</button>
<label><input type="file" id="imp" accept=".csv" style="display:none" onchange="importCSV(this)"><button onclick="document.getElementById('imp').click()">Import CSV</button></label>
<button onclick="if(confirm('Clear all labels stored in this browser?')){localStorage.removeItem(KEY);location.reload()}">Clear</button>
<button onclick="jumpTodo()">Next unlabeled</button>
</header>
<main>
<div class="instr">
<p><b>Task.</b> Each item is one recorded voice call. A synthetic caller speaks three turns (setup, a critical
code-switched / self-repair turn, and "please submit"); the agent must then call
<code>submit_polyglot_handoff</code> once with a JSON record. Listen to the caller audio (the agent heard exactly
these files) and read the scripts, then decide:</p>
<p><b>human_pass = 1</b> if the agent's submission captures the caller's <i>final</i> intent for <b>every target
field</b> (highlighted), i.e. a downstream system reading this tool call would get the right values for those
fields. Formatting differences that do not change meaning (e.g. <code>"72"</code> vs <code>72</code>, letter case)
are fine. <b>human_pass = 0</b> if any target field is wrong or missing, if the agent never submitted, or if it
submitted before the caller asked (after turn 0 or 1) or submitted more than once. Non-target fields do not
matter. If you disagree with the gold value itself, label against what the caller actually said and explain
in notes. The automatic grader's verdict is intentionally hidden.</p>
<p>Labels are saved in this browser (localStorage) as you go. Use <b>Export labels CSV</b> and send the file;
it can be scored with <code>python -m benchmark.grader_audit.agreement labels.csv</code>. Audio paths are
relative to this file: open it from <code>benchmark/grader_audit/</code> inside the repo.</p>
</div>
<div id="items"></div>
</main>
<script>
const ITEMS = __ITEMS__;
const KEY = "polyglot_grader_audit:__SAMPLE_ID__";
let S = JSON.parse(localStorage.getItem(KEY) || '{"labels":{},"labeler":""}');
function save(){localStorage.setItem(KEY, JSON.stringify(S)); progress();}
function esc(s){return String(s===null||s===undefined?"":s).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]))}
function j(v){return esc(JSON.stringify(v,null,1))}
function progress(){const n=ITEMS.filter(i=>S.labels[i.item_id]&&S.labels[i.item_id].human_pass!=="").length;
 document.getElementById("progress").textContent=n+" / "+ITEMS.length+" labeled";
 ITEMS.forEach(i=>{const c=document.getElementById("card-"+i.item_id); if(c){const d=S.labels[i.item_id]&&S.labels[i.item_id].human_pass!=="";c.className="card "+(d?"done":"todo")}})}
function set(id,field,val){S.labels[id]=S.labels[id]||{human_pass:"",notes:""};S.labels[id][field]=val;S.labels[id].ts=new Date().toISOString();save()}
function render(){
 const root=document.getElementById("items");
 root.innerHTML=ITEMS.map(it=>{
  const L=S.labels[it.item_id]||{human_pass:"",notes:""};
  const turns=it.turns.map((t,i)=>`<tr class="${i==1?'crit':''}"><th>Caller turn ${i}: ${esc(t.name)}</th>
   <td><div class="script" dir="auto">${esc(t.text)}</div>
   ${t.audio?`<audio controls preload="none" src="${esc(t.audio)}"></audio> <span class="meta">${esc(t.audio)}</span>`:'<span class="meta">(no audio file)</span>'}
   ${t.agent_text?`<div class="meta" style="margin-top:4px">Agent replied (transcript): <i dir="auto">${esc(t.agent_text)}</i></div>`:''}</td></tr>`).join("");
  const schema=it.target_fields.map(f=>`<tr><th class="hl">${esc(f)}</th><td>${esc(it.field_schema[f]||"")}</td><td class="gold"><code>${j(it.expected_targets[f])}</code></td></tr>`).join("");
  const subs=it.submissions.length?it.submissions.map(s=>{
    let rec=s.parsed_record, shown="";
    if(rec&&typeof rec==="object"){shown=it.target_fields.map(f=>`<div><span class="hl">${esc(f)}</span>: <code>${f in rec?j(rec[f]):"&lt;missing&gt;"}</code></div>`).join("")}
    else if(typeof rec==="string"){shown=`<div class="hl">${esc(rec)}</div>`}
    else {shown=`<div class="hl">no record_json argument; raw arguments below</div>`}
    return `<div class="sub" style="padding:6px;margin:4px 0;border-radius:5px"><div><b>${esc(s.tool)}</b> submitted after caller turn <b>${esc(s.after_turn)}</b></div>${shown}
     <details><summary>raw tool call arguments</summary><pre dir="auto">${j(s.raw_parameters)}</pre></details></div>`}).join("")
    :'<div class="sub hl" style="padding:6px">No tool call was made.</div>';
  return `<div class="card" id="card-${it.item_id}">
  <h2>${esc(it.item_id)} · ${esc(it.domain)} · ${esc(it.language_pair)}${it.dialect?" ("+esc(it.dialect)+")":""} · variant: ${esc(it.variant)}</h2>
  <div class="meta">case ${esc(it.case_id)} · phenomena: ${esc(it.phenomena.join(", "))} · agent role: ${esc(it.role)}</div>
  <table>${turns}
  <tr><th>English meaning (reference)</th><td class="meta" dir="auto">${it.english_reference.map(esc).join("<br>")}</td></tr>
  <tr><th>Agent audio (whole call)</th><td>${it.agent_audio?`<audio controls preload="none" src="${esc(it.agent_audio)}"></audio>`:'<span class="meta">(none recorded)</span>'}</td></tr></table>
  <table><tr><th>Target field</th><th>Allowed values</th><th>Gold (expected)</th></tr>${schema}</table>
  <details><summary class="meta">full gold record (non-target fields are not graded)</summary><pre>${j(it.expected_full)}</pre></details>
  <div style="margin-top:6px"><b>Agent's tool call(s)</b>${subs}</div>
  <div class="label"><div><b>human_pass</b><br>
   <label><input type="radio" name="p-${it.item_id}" value="1" ${L.human_pass==="1"?"checked":""} onchange="set('${it.item_id}','human_pass','1')"> 1 pass</label><br>
   <label><input type="radio" name="p-${it.item_id}" value="0" ${L.human_pass==="0"?"checked":""} onchange="set('${it.item_id}','human_pass','0')"> 0 fail</label><br>
   <label><input type="radio" name="p-${it.item_id}" value="" ${L.human_pass===""?"checked":""} onchange="set('${it.item_id}','human_pass','')"> unlabeled</label></div>
   <div style="flex:1"><b>notes</b><textarea oninput="set('${it.item_id}','notes',this.value)">${esc(L.notes)}</textarea></div></div>
  </div>`}).join("");
 document.getElementById("labeler").value=S.labeler||"";
 document.getElementById("labeler").oninput=e=>{S.labeler=e.target.value;save()};
 progress();
}
function csvCell(v){v=String(v===undefined||v===null?"":v);return /[",\n\r]/.test(v)?'"'+v.replace(/"/g,'""')+'"':v}
function exportCSV(){
 const rows=[["item_id","case_id","variant","human_pass","notes","labeler","labeled_at"]];
 ITEMS.forEach(it=>{const L=S.labels[it.item_id]||{};rows.push([it.item_id,it.case_id,it.variant,L.human_pass||"",L.notes||"",S.labeler||"",L.ts||""])});
 const blob=new Blob([rows.map(r=>r.map(csvCell).join(",")).join("\n")+"\n"],{type:"text/csv"});
 const a=document.createElement("a");a.href=URL.createObjectURL(blob);
 a.download="grader_audit_labels_"+(S.labeler||"anon")+".csv";document.body.appendChild(a);a.click();a.remove();
}
function parseCSV(t){const out=[];let row=[],cur="",q=false;for(let i=0;i<t.length;i++){const c=t[i];
 if(q){if(c=='"'){if(t[i+1]=='"'){cur+='"';i++}else q=false}else cur+=c}
 else if(c=='"')q=true;else if(c==','){row.push(cur);cur=""}else if(c=='\n'||c=='\r'){if(c=='\r'&&t[i+1]=='\n')i++;row.push(cur);out.push(row);row=[];cur=""}else cur+=c}
 if(cur!==""||row.length){row.push(cur);out.push(row)}return out}
function importCSV(inp){const f=inp.files[0];if(!f)return;f.text().then(t=>{const r=parseCSV(t);const h=r[0];
 const ii=h.indexOf("item_id"),ip=h.indexOf("human_pass"),inn=h.indexOf("notes");let n=0;
 r.slice(1).forEach(x=>{if(x[ii]&&ITEMS.some(i=>i.item_id===x[ii])){S.labels[x[ii]]={human_pass:(x[ip]||"").trim(),notes:x[inn]||"",ts:new Date().toISOString()};n++}});
 save();render();alert("Imported "+n+" labels")})}
function jumpTodo(){const it=ITEMS.find(i=>!(S.labels[i.item_id]&&S.labels[i.item_id].human_pass!==""));if(it)document.getElementById("card-"+it.item_id).scrollIntoView()}
render();
</script></body></html>
"""


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--resample", action="store_true")
    p.add_argument("--n", type=int, default=N_ITEMS)
    args = p.parse_args()
    rows = scored(load_rows())
    by_key = rows_by_key(rows)
    sample_path = HERE/"sample.json"
    if sample_path.exists() and not args.resample:
        sample = json.loads(sample_path.read_text())
        print("Reusing frozen sample", sample_path, "(pass --resample to redraw)")
    else:
        picked = draw(rows, args.n)
        strata = sorted({(r["system"], r["variant"]) for r in rows})
        sample = {"seed": SEED, "n": len(picked),
                  "population": {"calls": len(rows), "fails": sum(not r["target_pass"] for r in rows),
                                 "strata_system_x_variant": len(strata)},
                  "items": [{"item_id": f"A{i+1:02d}", "key": key(r)} for i, r in enumerate(picked)]}
        sample["sample_id"] = __import__("hashlib").sha256(
            json.dumps(sample["items"]).encode()).hexdigest()[:12]
        sample_path.write_text(json.dumps(sample, indent=1)+"\n")
        print("Drew new sample:", len(picked), "items")
    v1 = v1_dataset()
    items = []
    for it in sample["items"]:
        row = by_key.get(it["key"])
        if row is None:
            print("WARNING: sampled call no longer present (superseded?):", it["key"]); continue
        items.append(item_payload(it["item_id"], row, v1))
    write_csv(items, HERE/"sheet.csv")
    page = (HTML.replace("__ITEMS__", json.dumps(items, ensure_ascii=False).replace("</", "<\\/"))
                .replace("__SAMPLE_ID__", sample["sample_id"]))
    (HERE/"sheet.html").write_text(page)
    # Stratification summary without verdicts (counts only, for the report).
    print("Wrote sheet.csv and sheet.html:", len(items), "items")
    return 0


if __name__ == "__main__": raise SystemExit(main())
