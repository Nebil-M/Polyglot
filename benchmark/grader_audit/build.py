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

from benchmark.voice_run import domain_specs
from benchmark.run import dataset as base_dataset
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


def item_payload(item_id, row, base):
    ds = dataset(row["_runs"]); case = case_of(row)
    spec = domain_specs(ds["data"], base["domains"], [case])[case["domain"]]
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
<title>Polyglot grader audit</title>
<style>
*{box-sizing:border-box}
html,body{height:100%}
body{font:16px/1.45 -apple-system,Segoe UI,Helvetica,Arial,sans-serif;margin:0;background:#f2f3f6;color:#1d1f24;display:flex;flex-direction:column}
.top{background:#fff;border-bottom:1px solid #dde0e6;padding:10px 28px 0}
.hl{display:flex;justify-content:space-between;align-items:baseline;gap:12px}
.pos{font-size:15px;font-weight:600;color:#333}
.saved{font-size:13px;color:#2a9d55}.saved.err{color:#c43d3d}
.rule{font-size:15px;color:#444;margin:4px 0 8px}
.bar{height:4px;background:#e4e7ec;margin:0 -28px}.bar>div{height:100%;background:#2a9d55;transition:width .2s}
main{flex:1;display:flex;justify-content:center;align-items:flex-start;padding:22px 28px;overflow:hidden}
.card{width:100%;max-width:1100px;background:#fff;border:1px solid #dde0e6;border-radius:14px;padding:26px 34px}
.said{display:flex;gap:18px;align-items:flex-start}
.play{flex:none;width:58px;height:58px;border-radius:50%;border:none;background:#1d2733;color:#fff;font-size:22px;cursor:pointer}
.play.on{background:#e3a21a}
.sent{font-size:26px;line-height:1.4;font-weight:500}
.eng{font-size:17px;color:#777;margin-top:6px}
.who{font-size:13px;color:#888;text-transform:uppercase;letter-spacing:.05em;margin-bottom:4px}
table{border-collapse:collapse;width:100%;margin-top:24px}
th{font-size:14px;color:#666;font-weight:600;text-align:left;padding:6px 14px;border-bottom:2px solid #dde0e6}
td{font-size:22px;padding:12px 14px;border-bottom:1px solid #eceef2;vertical-align:top}
td.v{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:21px;word-break:break-word}
td.f{font-weight:600;width:22%}
td .nil{color:#999;font-style:italic;font-family:-apple-system,Segoe UI,Helvetica,Arial,sans-serif}
.warn{margin-top:16px;font-size:18px;color:#8a4b00;background:#fff3dc;border-radius:8px;padding:8px 14px;display:inline-block}
.btns{display:flex;gap:16px;margin-top:26px;align-items:stretch}
.btns button{flex:1;font-size:24px;font-weight:700;padding:18px 10px;border-radius:12px;border:3px solid;background:#fff;cursor:pointer}
.ok{border-color:#2a9d55!important;color:#1e7a41}.ok.sel,.ok:hover{background:#2a9d55!important;color:#fff}
.bad{border-color:#c43d3d!important;color:#a52d2d}.bad.sel,.bad:hover{background:#c43d3d!important;color:#fff}
.uns{border-color:#b8902a!important;color:#8a6a10;flex:.6!important}.uns.sel,.uns:hover{background:#d9a93a!important;color:#fff}
.back{flex:.35!important;border-color:#bbb!important;color:#555;font-size:18px!important}
.done{text-align:center;padding:50px 20px}.done h2{font-size:30px;margin:0 0 10px}
.done .big{font-size:46px;font-weight:700;margin:10px 0}.done .k{font-size:22px}
.meta{color:#777;font-size:14px}
a.dl{position:fixed;right:10px;bottom:6px;font-size:11px;color:#aab}
</style></head><body>
<div class="top">
 <div class="hl"><span class="pos" id="pos"></span><span id="saved" class="saved"></span></div>
 <div class="rule">Correct = the agent submitted what the caller finally meant, once, after being asked. Ignore formatting.</div>
 <div class="bar"><div id="barfill" style="width:0"></div></div>
</div>
<main><div id="card" class="card"></div></main>
<a href="#" class="dl" onclick="exportCSV();return false">backup</a>
<script>
const ALL_ITEMS = __ITEMS__;
const QS = new URLSearchParams(location.search);
const LANG = (QS.get("lang")||"").toLowerCase().trim();
const ITEMS = LANG ? ALL_ITEMS.filter(i=>(i.language_pair||"").split("-")[0]===LANG) : ALL_ITEMS;
const KEY = "polyglot_grader_audit:__SAMPLE_ID__";
const FIELD = {contact_phone:"Phone",account_id:"Account ID",seats:"Seats",budget_amount:"Budget",budget_usd:"Budget (USD)",
 budget_status:"Budget status",currency:"Currency",close_date:"Close date",discount_percent:"Discount %",product:"Product",
 deadline:"Deadline",commitment:"Commitment",request:"Request",status:"Status"};
let S = JSON.parse(localStorage.getItem(KEY) || '{"labels":{},"labeler":""}');
S.labels = S.labels || {};
if (QS.get("name")) S.labeler = QS.get("name");
let cur = 0, SERVER=false, LAST=null;
function esc(s){return String(s===null||s===undefined?"":s).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]))}
function lab(id){const L=S.labels[id];return L&&["1","0","u"].includes(L.human_pass)?L.human_pass:""}
function allDone(){return ITEMS.every(i=>lab(i.item_id))}
function save(){localStorage.setItem(KEY, JSON.stringify(S)); progress();}
function status(t,err){const e=document.getElementById("saved");e.textContent=t;e.className="saved"+(err?" err":"")}
function post(body){if(!SERVER){status("Saved in browser only (no server)",true);return Promise.resolve()}
 status("Saving…");
 return fetch("/label",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)})
  .then(r=>{if(!r.ok)throw new Error(r.status);return r.json()})
  .then(j=>{LAST=j;status("Saved ✓");if(allDone()&&document.querySelector(".done"))showDone()})
  .catch(e=>status("NOT saved to server ("+e.message+") — kept in browser",true))}
function progress(){const n=ITEMS.filter(i=>lab(i.item_id)).length;
 document.getElementById("barfill").style.width=(100*n/ITEMS.length)+"%";
 const it=ITEMS[cur];
 document.getElementById("pos").textContent=(it?it.item_id+" · "+(cur+1)+" of "+ITEMS.length:"")+"   ·   "+n+" labeled"+(S.labeler?"   ·   "+S.labeler:"")}
function show(v,missing){if(missing)return '<span class="nil">(missing)</span>';
 if(v===null||v===undefined||v==="")return '<span class="nil">— none / left open</span>';
 return esc(typeof v==="object"?JSON.stringify(v):String(v))}
function recOf(s){const r=s&&s.parsed_record;return r&&typeof r==="object"&&!Array.isArray(r)?r:null}
function warning(subs){
 if(!subs.length) return "⚠ Agent never submitted";
 const early=subs[0].after_turn<2;
 if(subs.length>1) return `⚠ Agent submitted ${subs.length} times${early?" (first one before the caller asked)":""} — showing the final submission`;
 return early?"⚠ Agent submitted before the caller asked":"";
}
function render(){
 const it=ITEMS[cur], l=lab(it.item_id), t=it.turns[1]||{}, subs=it.submissions, last=subs[subs.length-1];
 const rec=recOf(last), eng=(it.english_reference||[])[1];
 const rows=it.target_fields.map(f=>{let a;
   if(!last) a='<span class="nil">(nothing submitted)</span>';
   else if(!rec) a='<span class="nil">(no readable record)</span>';
   else a=show(rec[f],!(f in rec));
   return `<tr><td class="f">${esc(FIELD[f]||f.replace(/_/g," "))}</td><td class="v">${show(it.expected_targets[f])}</td><td class="v">${a}</td></tr>`}).join("");
 const w=warning(subs);
 document.getElementById("card").innerHTML=`
 <div class="who">The caller said</div>
 <div class="said">${t.audio?`<button class="play" id="pb" onclick="toggle()" title="Play">▶</button><audio id="au" preload="auto" src="${esc(t.audio)}"></audio>`:""}
  <div><div class="sent" dir="auto">${esc(t.text)}</div>
  ${eng&&eng.trim()!==String(t.text||"").trim()?`<div class="eng">${esc(eng)}</div>`:""}</div></div>
 <table><tr><th>Field</th><th>Caller's final value</th><th>Agent submitted</th></tr>${rows}</table>
 ${w?`<div class="warn">${esc(w)}</div>`:""}
 <div class="btns">
  <button class="back" onclick="go(cur-1)">← Back</button>
  <button class="ok ${l==="1"?"sel":""}" onclick="label('1')">✓ Correct</button>
  <button class="bad ${l==="0"?"sel":""}" onclick="label('0')">✗ Wrong</button>
  <button class="uns ${l==="u"?"sel":""}" onclick="label('u')">? Unsure</button>
 </div>`;
 const a=document.getElementById("au");
 if(a){a.onplay=()=>{pb().textContent="❚❚";pb().classList.add("on")};a.onpause=a.onended=()=>{pb().textContent="▶";pb().classList.remove("on")}}
 progress(); history.replaceState(null,"","#"+it.item_id);
}
function pb(){return document.getElementById("pb")}
function toggle(){const a=document.getElementById("au");if(!a)return;if(a.paused){if(a.ended)a.currentTime=0;a.play()}else a.pause()}
function setL(id,o){S.labels[id]=Object.assign(S.labels[id]||{human_pass:"",notes:""},o,{ts:new Date().toISOString()});save();
 const L=S.labels[id];post({item_id:id,human_pass:L.human_pass,notes:L.notes||"",ts:L.ts,labeler:S.labeler||""})}
function stopAudio(){document.querySelectorAll("audio").forEach(a=>a.pause())}
function go(k){if(k<0||k>=ITEMS.length)return;stopAudio();cur=k;render()}
function nextTodo(){for(let d=1;d<=ITEMS.length;d++){const k=(cur+d)%ITEMS.length;if(!lab(ITEMS[k].item_id)){go(k);return}}}
function label(v){setL(ITEMS[cur].item_id,{human_pass:v});
 if(ITEMS.some(i=>!lab(i.item_id))) setTimeout(nextTodo,150); else showDone()}
function showDone(){stopAudio();const c=document.getElementById("card");const st=LAST||{};
 if(LANG){c.innerHTML=`<div class="done"><h2>Your ${ITEMS.length} items are done, thanks ✓</h2>
  <div class="meta">${SERVER?"Saved to the server.":"No server: use the “backup” link to save your labels."}</div>
  <p><button class="back" style="padding:10px 18px;border:2px solid #bbb;border-radius:10px;background:#fff" onclick="render()">← Review</button></p></div>`;progress();return}
 const pct=st.agreement==null?"—":(100*st.agreement).toFixed(1)+"%",k=st.kappa==null?"—":st.kappa.toFixed(3);
 c.innerHTML=`<div class="done"><h2>All ${ITEMS.length} items labeled ✓</h2>
  ${SERVER?`<div class="meta">Saved to benchmark/grader_audit/labels/human_labels.csv</div>
  <div class="big">${pct} agreement</div><div class="k">Cohen's κ = ${k} <span class="meta">(n = ${st.n??"?"} pass/fail labels; unsure excluded)</span></div>`
  :`<div class="big">Done</div><div class="meta">No server: use the “backup” link to save your labels.</div>`}
  <p><button style="padding:10px 18px;border:2px solid #bbb;border-radius:10px;background:#fff" onclick="render()">← Review</button></p></div>`;progress()}
document.addEventListener("keydown",e=>{
 if(e.metaKey||e.ctrlKey||e.altKey)return;
 const tag=(e.target.tagName||"").toLowerCase(); if(tag==="textarea"||tag==="input")return;
 const k=e.key;
 if(k==="p"||k==="P")label("1");else if(k==="f"||k==="F")label("0");else if(k==="u"||k==="U")label("u");
 else if(k==="ArrowRight")go(cur+1);else if(k==="ArrowLeft")go(cur-1);
 else if(k===" "){toggle()}
 else return;
 e.preventDefault();
});
function csvCell(v){v=String(v===undefined||v===null?"":v);return /[",\n\r]/.test(v)?'"'+v.replace(/"/g,'""')+'"':v}
function exportCSV(){
 const rows=[["item_id","case_id","variant","human_pass","unsure","notes","labeler","labeled_at"]];
 ITEMS.forEach(it=>{const L=S.labels[it.item_id]||{},l=lab(it.item_id);
  rows.push([it.item_id,it.case_id,it.variant,l==="1"||l==="0"?l:"",l==="u"?"1":"",L.notes||"",L.labeler||S.labeler||"",L.ts||""])});
 const blob=new Blob([rows.map(r=>r.map(csvCell).join(",")).join("\n")+"\n"],{type:"text/csv"});
 const a=document.createElement("a");a.href=URL.createObjectURL(blob);
 const who=(S.labeler||"anon").trim().replace(/[^A-Za-z0-9_-]+/g,"_")||"anon";
 a.download="grader_audit_labels_"+who+(LANG?"_"+LANG:"")+".csv";document.body.appendChild(a);a.click();a.remove();
}
function start(){
 if(!ITEMS.length){document.getElementById("card").innerHTML=`<div class="done"><h2>No items for lang=${esc(LANG)}</h2><div class="meta">Use ?lang=ar, fr or pl</div></div>`;return}
 const h=location.hash.slice(1),k=ITEMS.findIndex(i=>i.item_id===h);
 if(k>=0)cur=k;else{const t=ITEMS.findIndex(i=>!lab(i.item_id));cur=t>=0?t:0}
 if(allDone()&&k<0)showDone();else render()}
fetch("/labels",{cache:"no-store"}).then(r=>{if(!r.ok)throw 0;return r.json()}).then(j=>{
 SERVER=true;LAST=j.stats||null;S={labels:j.labels||{},labeler:S.labeler||""};save();
 status("Connected");start()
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
    base = base_dataset()
    items = []
    for it in sample["items"]:
        row = by_key.get(it["key"])
        if row is None:
            print("WARNING: sampled call no longer present (superseded?):", it["key"]); continue
        items.append(item_payload(it["item_id"], row, base))
    write_csv(items, HERE/"sheet.csv")
    page = (HTML.replace("__ITEMS__", json.dumps(items, ensure_ascii=False).replace("</", "<\\/"))
                .replace("__SAMPLE_ID__", sample["sample_id"]))
    (HERE/"sheet.html").write_text(page)
    # Stratification summary without verdicts (counts only, for the report).
    print("Wrote sheet.csv and sheet.html:", len(items), "items")
    return 0


if __name__ == "__main__": raise SystemExit(main())
