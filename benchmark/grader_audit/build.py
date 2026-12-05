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
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Polyglot grader audit — blind labeling</title>
<style>
*{box-sizing:border-box}
body{font:15px/1.5 -apple-system,Segoe UI,Helvetica,Arial,sans-serif;margin:0;background:#eef0f4;color:#1d1f24}
header{position:sticky;top:0;z-index:10;background:#1d2733;color:#fff;padding:10px 20px 8px}
.hrow{display:flex;gap:14px;align-items:center;flex-wrap:wrap}
header b.t{font-size:16px}
header input{font-size:14px;padding:3px 6px;border-radius:4px;border:1px solid #556}
button{cursor:pointer;border:1px solid #889;border-radius:6px;padding:5px 12px;background:#fff;font-size:14px}
header button{background:#2e3c4d;color:#fff;border-color:#4b5b6e}
header button:hover{background:#3b4c61}
.bar{flex:1;min-width:180px;height:10px;background:#3a4756;border-radius:5px;overflow:hidden}
.bar>div{height:100%;background:#4cc38a;transition:width .2s}
#progress{font-weight:600;white-space:nowrap}
.saved{font-size:13px;min-width:120px;color:#9fe3bf}.saved.err{color:#ffb3a8}
a.dl{font-size:11px;color:#9aa8b8}
.done{text-align:center;padding:40px 20px}.done h2{font-size:28px;margin:0 0 10px}
.done .big{font-size:44px;font-weight:700;margin:10px 0}.done .k{font-size:22px}
#map{display:flex;flex-wrap:wrap;gap:4px;margin-top:8px}
#map a{display:inline-block;min-width:38px;text-align:center;font-size:12px;padding:2px 0;border-radius:4px;cursor:pointer;
 background:#3a4756;color:#cfd6df;text-decoration:none;border:2px solid transparent;user-select:none}
#map a.l{background:#4cc38a;color:#0f2a1c}#map a.u{background:#e7b93c;color:#3a2a00}
#map a.cur{border-color:#fff}
main{max-width:1200px;margin:0 auto;padding:16px 20px 60px}
.instr{background:#fff8d6;border:1px solid #e6d27a;border-radius:8px;padding:10px 16px;margin-bottom:12px;font-size:15px}
.legend{font-size:13px;color:#444;margin-top:4px}
kbd{display:inline-block;border:1px solid #aaa;border-bottom-width:2px;border-radius:4px;padding:0 5px;font:12px ui-monospace,Menlo,monospace;background:#fff}
.card{background:#fff;border:1px solid #d3d7df;border-radius:10px;padding:18px 22px}
.chead{display:flex;justify-content:space-between;align-items:baseline;gap:10px;flex-wrap:wrap}
.chead h2{margin:0;font-size:20px}
.meta{color:#666;font-size:13px}
.task{font-size:19px;margin:8px 0 14px;padding:10px 14px;background:#eef4ff;border-radius:8px}
.task code{font-size:17px;background:#dfe9ff;padding:1px 6px;border-radius:4px}
h3{font-size:14px;text-transform:uppercase;letter-spacing:.04em;color:#555;margin:18px 0 6px}
.turn{border:1px solid #e1e4ea;border-radius:8px;padding:10px 14px;margin:8px 0}
.turn.crit{background:#fff6dc;border:2px solid #e3b23c}
.turn .lab{font-weight:600;font-size:14px;color:#333}
.turn.crit .lab{color:#8a5a00}
.turn audio{width:100%;height:44px;margin:6px 0}
.script{font-size:18px}
.eng{margin-top:6px;font-size:15px;color:#333;border-left:3px solid #e3b23c;padding-left:8px}
.agtxt{margin-top:4px;font-size:13px;color:#666}
table.cmp{border-collapse:collapse;width:100%}
table.cmp td,table.cmp th{border:1px solid #dde0e6;padding:8px 10px;vertical-align:top;text-align:left}
table.cmp th{background:#f3f4f7;font-size:13px}
table.cmp td{font:16px/1.4 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;word-break:break-word}
table.cmp td.f{font-weight:700}
pre{white-space:pre-wrap;word-break:break-word;margin:4px 0;font-size:13px;background:#f6f7f9;padding:8px;border-radius:5px}
details{margin:6px 0}summary{cursor:pointer;color:#345;font-size:14px}
.timing{font-size:17px;padding:10px 14px;background:#f3f4f7;border-radius:8px}
.decide{margin-top:20px;padding:14px;background:#f7f8fa;border-radius:10px;display:flex;gap:14px;align-items:stretch;flex-wrap:wrap}
.decide button{font-size:22px;font-weight:700;padding:16px 34px;border-radius:10px;border:3px solid #999;background:#fff}
.decide button.pass{border-color:#2a9d55;color:#1e7a41}.decide button.fail{border-color:#c43d3d;color:#a52d2d}
.decide button.unsure{border-color:#b8902a;color:#8a6a10;font-size:18px}
.decide button.pass.sel{background:#2a9d55;color:#fff}.decide button.fail.sel{background:#c43d3d;color:#fff}
.decide button.unsure.sel{background:#d9a93a;color:#fff}
.decide textarea{flex:1;min-width:240px;min-height:70px;font-size:14px;padding:8px;border-radius:8px;border:1px solid #bbb}
.nav{display:flex;justify-content:space-between;margin-top:12px}
.nav button{font-size:15px}
</style></head><body>
<header>
 <div class="hrow">
  <b class="t">Polyglot grader audit<span id="langtag"></span></b>
  <label>Labeler <input id="labeler" size="12" placeholder="your name"></label>
  <div class="bar"><div id="barfill" style="width:0"></div></div><span id="progress"></span>
  <span id="saved" class="saved"></span>
  <a href="#" class="dl" onclick="exportCSV();return false">download backup</a>
 </div>
 <div id="map"></div>
</header>
<main>
<div class="instr"><b>PASS</b> if the agent's submission has the caller's <b>final intended value for every target field</b>
AND it <b>submitted exactly once after the caller asked</b>. Formatting differences (spaces, dashes, case) don't matter.
Otherwise <b>FAIL</b>. Non-target fields don't matter. If you think the expected (gold) value is itself wrong, label by
what the caller actually said and explain in the note.
<div class="legend"><kbd>P</kbd> pass · <kbd>F</kbd> fail · <kbd>U</kbd> unsure · <kbd>←</kbd>/<kbd>→</kbd> prev/next ·
<kbd>Space</kbd> play/pause critical turn · <kbd>1</kbd><kbd>2</kbd><kbd>3</kbd> play caller turn 0/1/2 ·
every change is saved immediately; after a label it jumps to the next unlabeled item.</div></div>
<div id="card" class="card"></div>
</main>
<script>
const ALL_ITEMS = __ITEMS__;
const QS = new URLSearchParams(location.search);
const LANG = (QS.get("lang")||"").toLowerCase().trim();
const ITEMS = LANG ? ALL_ITEMS.filter(i=>(i.language_pair||"").split("-")[0]===LANG) : ALL_ITEMS;
const KEY = "polyglot_grader_audit:__SAMPLE_ID__";
const DOMAIN = {deal_desk:"Deal-desk handoff",revenue:"Sales handoff",workplace:"Meeting action-item handoff",support:"Support-ticket handoff"};
let S = JSON.parse(localStorage.getItem(KEY) || '{"labels":{},"labeler":""}');
S.labels = S.labels || {};
if (QS.get("name")) S.labeler = QS.get("name");
let cur = 0;
let SERVER=false, LAST=null, noteTimer=null;
function save(){localStorage.setItem(KEY, JSON.stringify(S)); progress();}
function status(t,err){const e=document.getElementById("saved");e.textContent=t;e.className="saved"+(err?" err":"")}
function post(body){if(!SERVER){status("Saved in browser only (no server)",true);return Promise.resolve()}
 status("Saving…");
 return fetch("/label",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)})
  .then(r=>{if(!r.ok)throw new Error(r.status);return r.json()})
  .then(j=>{LAST=j;status("Saved ✓");if(allDone()&&document.querySelector(".done"))showDone()})
  .catch(e=>status("NOT saved to server ("+e.message+") — kept in browser",true))}
function allDone(){return ITEMS.every(i=>lab(i.item_id))}
function esc(s){return String(s===null||s===undefined?"":s).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]))}
function val(v){return v===undefined?"<missing>":JSON.stringify(v)}
function lab(id){const L=S.labels[id];return L&&["1","0","u"].includes(L.human_pass)?L.human_pass:""}
function human(f){return f.replace(/_/g," ")}
function progress(){
 const n=ITEMS.filter(i=>lab(i.item_id)).length;
 document.getElementById("progress").textContent=n+" / "+ITEMS.length+" labeled";
 document.getElementById("barfill").style.width=(100*n/ITEMS.length)+"%";
 document.getElementById("map").innerHTML=ITEMS.map((it,k)=>{const l=lab(it.item_id);
  return `<a class="${l==="u"?"u":l?"l":""} ${k===cur?"cur":""}" title="${esc(it.item_id)}: ${l==="u"?"unsure":l?"labeled":"unlabeled"}" onclick="go(${k})">${esc(it.item_id)}</a>`}).join("");
}
function timing(subs){
 if(!subs.length) return "Agent never submitted.";
 const t=subs.map(s=>s.after_turn);
 if(subs.length===1) return t[0]===2?"Agent submitted once, after the caller asked (turn 2).":
   `Agent submitted once, on turn ${t[0]} — before the caller asked to submit (turn 2).`;
 return `Agent submitted ${subs.length} times; first on turn ${t[0]}, then on turn${t.length>2?"s":""} ${t.slice(1).join(", ")}. (The caller asked on turn 2.)`;
}
function recOf(s){const r=s.parsed_record;return r&&typeof r==="object"&&!Array.isArray(r)?r:null}
function render(){
 const it=ITEMS[cur], L=S.labels[it.item_id]||{}, l=lab(it.item_id);
 const tf=it.target_fields;
 const task=`${esc(DOMAIN[it.domain]||human(it.domain)+" handoff")}: did the agent record the caller's <b>FINAL</b> ${tf.map(f=>`<code>${esc(f)}</code>`).join(tf.length>1?" and ":"")}?`;
 const turns=it.turns.map((t,i)=>`<div class="turn ${i===1?"crit":""}"><div class="lab">Caller turn ${i} — ${esc(t.name)}${i===1?" ★ critical turn":""}</div>
  ${t.audio?`<audio id="au${i}" controls preload="none" src="${esc(t.audio)}"></audio>`:'<div class="meta">(no audio file)</div>'}
  <div class="script" dir="auto">${esc(t.text)}</div>
  ${i===1&&it.english_reference&&it.english_reference[1]&&it.english_reference[1]!==t.text?`<div class="eng"><b>English meaning:</b> ${esc(it.english_reference[1])}</div>`:""}
  ${t.agent_text?`<div class="agtxt">Agent said (transcript): <i dir="auto">${esc(t.agent_text)}</i></div>`:""}</div>`).join("");
 const subs=it.submissions;
 const subHead=subs.length>1?subs.map((s,k)=>`<th>agent submitted #${k+1} (turn ${esc(s.after_turn)})</th>`).join(""):"<th>agent submitted</th>";
 const cell=(s,f)=>{if(!s) return "(no submission)";const r=recOf(s);
   if(r) return esc(val(r[f]));
   return typeof s.parsed_record==="string"?esc(s.parsed_record):"(no record_json argument — see full submission)"};
 const rows=tf.map(f=>`<tr><td class="f">${esc(f)}</td><td>${esc(val(it.expected_targets[f]))}</td>${
   subs.length>1?subs.map(s=>`<td>${cell(s,f)}</td>`).join(""):`<td>${cell(subs[0],f)}</td>`}</tr>`).join("");
 const allowed=tf.map(f=>`<div><b>${esc(f)}</b>: ${esc(it.field_schema[f]||"")}</div>`).join("");
 const full=subs.length?subs.map((s,k)=>`<div class="meta">Submission #${k+1} — ${esc(s.tool)}, after caller turn ${esc(s.after_turn)}</div><pre dir="auto">${esc(JSON.stringify(recOf(s)||s.raw_parameters,null,2))}</pre>`).join(""):"<div class='meta'>No tool call was made.</div>";
 document.getElementById("card").innerHTML=`
 <div class="chead"><h2>Item ${esc(it.item_id)} <span class="meta">(${cur+1} of ${ITEMS.length})</span></h2>
  <span class="meta">${esc(it.language_pair)}${it.dialect?" ("+esc(it.dialect)+")":""} · variant ${esc(it.variant)} · ${esc(it.case_id)}</span></div>
 <div class="task">${task}</div>
 <h3>Caller audio &amp; script</h3>${turns}
 <h3>Target fields</h3>
 <table class="cmp"><tr><th>target field</th><th>expected (gold)</th>${subHead}</tr>${rows}</table>
 <details><summary>Allowed values for target fields</summary><div class="meta" style="padding:4px 8px">${allowed}</div></details>
 <details><summary>Full submission${subs.length>1?"s":""}</summary>${full}</details>
 <details><summary>Full gold record (non-target fields are not graded)</summary><pre>${esc(JSON.stringify(it.expected_full,null,2))}</pre></details>
 ${it.agent_audio?`<details><summary>Agent reply audio (whole call)</summary><audio controls preload="none" style="width:100%" src="${esc(it.agent_audio)}"></audio></details>`:""}
 <h3>Submission timing</h3><div class="timing">${esc(timing(subs))}</div>
 <div class="decide">
  <button class="pass ${l==="1"?"sel":""}" onclick="label('1')">PASS <kbd>P</kbd></button>
  <button class="fail ${l==="0"?"sel":""}" onclick="label('0')">FAIL <kbd>F</kbd></button>
  <button class="unsure ${l==="u"?"sel":""}" onclick="label('u')">Unsure <kbd>U</kbd></button>
  <textarea id="note" placeholder="Optional note (why? anything odd?)">${esc(L.notes||"")}</textarea>
 </div>
 <div class="nav"><button onclick="go(cur-1)">← Prev</button><button onclick="nextTodo()">Next unlabeled</button><button onclick="go(cur+1)">Next →</button></div>`;
 document.getElementById("note").oninput=e=>{setL(it.item_id,{notes:e.target.value},500)};
 progress();
 location.hash=it.item_id;
}
function setL(id,o,delay){S.labels[id]=Object.assign(S.labels[id]||{human_pass:"",notes:""},o,{ts:new Date().toISOString()});save();
 const L=S.labels[id],body={item_id:id,human_pass:L.human_pass,notes:L.notes,ts:L.ts,labeler:S.labeler||""};
 clearTimeout(noteTimer);if(delay){status("Typing…");noteTimer=setTimeout(()=>post(body),delay)}else post(body)}
function stopAudio(){document.querySelectorAll("audio").forEach(a=>a.pause())}
function go(k){if(k<0||k>=ITEMS.length)return;stopAudio();cur=k;render();window.scrollTo(0,0)}
function nextTodo(){for(let d=1;d<=ITEMS.length;d++){const k=(cur+d)%ITEMS.length;if(!lab(ITEMS[k].item_id)){go(k);return}}}
function label(v){const id=ITEMS[cur].item_id;const n=document.getElementById("note");
 setL(id,{human_pass:v,notes:n?n.value:""});
 if(ITEMS.some(i=>!lab(i.item_id))) setTimeout(nextTodo,250); else showDone()}
function showDone(){stopAudio();const c=document.getElementById("card");const st=LAST||{};
 if(LANG){c.innerHTML=`<div class="done"><h2>Your ${ITEMS.length} items are done, thanks ✓</h2>
  <div class="meta">${SERVER?"Saved to the server.":"No server: use “download backup” to save your labels."}</div>
  <p><button onclick="render()">Review current item</button></p></div>`;progress();return}
 const pct=st.agreement==null?"—":(100*st.agreement).toFixed(1)+"%",k=st.kappa==null?"—":st.kappa.toFixed(3);
 c.innerHTML=`<div class="done"><h2>All ${ITEMS.length} items labeled ✓</h2>
  ${SERVER?`<div class="meta">Saved to benchmark/grader_audit/labels/human_labels.csv</div>
  <div class="big">${pct} agreement</div><div class="k">Cohen's κ = ${k} <span class="meta">(n = ${st.n??"?"} pass/fail labels; unsure excluded)</span></div>`
  :`<div class="big">Done</div><div class="meta">No server: use “download backup” to save your labels.</div>`}
  <p><button onclick="render()">Review current item</button></p></div>`;progress()}
function play(i,toggle){const a=document.getElementById("au"+i);if(!a)return;
 if(toggle&&!a.paused){a.pause();return}
 document.querySelectorAll("audio").forEach(x=>{if(x!==a)x.pause()});if(!toggle)a.currentTime=0;a.play()}
document.addEventListener("keydown",e=>{
 if(e.metaKey||e.ctrlKey||e.altKey)return;
 const tag=(e.target.tagName||"").toLowerCase();
 if(tag==="textarea"||tag==="input"){if(e.key==="Escape")e.target.blur();return}
 const k=e.key;
 if(k==="p"||k==="P")label("1");else if(k==="f"||k==="F")label("0");else if(k==="u"||k==="U")label("u");
 else if(k==="ArrowRight")go(cur+1);else if(k==="ArrowLeft")go(cur-1);
 else if(k===" "){e.preventDefault();play(1,true)}
 else if(k==="1"||k==="2"||k==="3")play(+k-1,false);
 else return;
 if(k!==" ")e.preventDefault();
});
function csvCell(v){v=String(v===undefined||v===null?"":v);return /[",\n\r]/.test(v)?'"'+v.replace(/"/g,'""')+'"':v}
function exportCSV(){
 // agreement.py reads item_id + human_pass (1/0; blank = not counted) + notes. Unsure -> blank human_pass, unsure=1.
 const rows=[["item_id","case_id","variant","human_pass","unsure","notes","labeler","labeled_at"]];
 ITEMS.forEach(it=>{const L=S.labels[it.item_id]||{},l=lab(it.item_id);
  rows.push([it.item_id,it.case_id,it.variant,l==="1"||l==="0"?l:"",l==="u"?"1":"",L.notes||"",S.labeler||"",L.ts||""])});
 const blob=new Blob([rows.map(r=>r.map(csvCell).join(",")).join("\n")+"\n"],{type:"text/csv"});
 const a=document.createElement("a");a.href=URL.createObjectURL(blob);
 const who=(S.labeler||"anon").trim().replace(/[^A-Za-z0-9_-]+/g,"_")||"anon";
 a.download="grader_audit_labels_"+who+".csv";document.body.appendChild(a);a.click();a.remove();
}
document.getElementById("labeler").value=S.labeler||"";
let labTimer=null;
document.getElementById("labeler").oninput=e=>{S.labeler=e.target.value;save();clearTimeout(labTimer);
 labTimer=setTimeout(()=>post({labeler:S.labeler}),500)};
function start(){document.getElementById("labeler").value=S.labeler||"";
 if(LANG)document.getElementById("langtag").textContent=" · "+LANG+" ("+ITEMS.length+" items)";
 if(!ITEMS.length){document.getElementById("card").innerHTML=`<div class="done"><h2>No items for lang=${esc(LANG)}</h2><div class="meta">Use ?lang=ar, fr or pl</div></div>`;return}
 const h=location.hash.slice(1),k=ITEMS.findIndex(i=>i.item_id===h);
 if(k>=0)cur=k;else{const t=ITEMS.findIndex(i=>!lab(i.item_id));cur=t>=0?t:0}
 if(allDone()&&k<0)showDone();else render()}
fetch("/labels",{cache:"no-store"}).then(r=>{if(!r.ok)throw 0;return r.json()}).then(j=>{
 SERVER=true;LAST=j.stats||null;S={labels:j.labels||{},labeler:S.labeler||""};save();
 status("Connected — labels save to server");start()
}).catch(()=>{status("No server — saving in browser only",true);start()});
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
