"""Local labeling server for the blind grader audit (stdlib only).

Serves the repo root (so sheet.html's relative audio paths resolve) and opens
/benchmark/grader_audit/sheet.html. Every label/note change in the page is
POSTed to /label; the server atomically rewrites ALL labels to
labels/human_labels.csv (the export format agreement.py reads) and reruns the
agreement computation. Agreement/kappa are returned only once every item has a
decision (pass/fail/unsure), so the labeler stays blind while labeling.

    ../.polyglot-venv/bin/python -m benchmark.grader_audit.serve [--port 8765] [--no-open]
"""
import argparse
import csv
import functools
import json
import os
import socket
import tempfile
import threading
import webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from benchmark.grader_audit.common import HERE, cohen_kappa

ROOT = HERE.parent.parent
LABELS = HERE/"labels"/"human_labels.csv"
COLS = ["item_id", "case_id", "variant", "human_pass", "unsure", "notes", "labeler", "labeled_at"]
PAGE = "/benchmark/grader_audit/sheet.html"
LOCK = threading.Lock()


def item_meta():
    with open(HERE/"sheet.csv", newline="") as fh:
        return {r["item_id"]: (r["case_id"], r["variant"]) for r in csv.DictReader(fh)}


META = item_meta()
ORDER = [it["item_id"] for it in json.loads((HERE/"sample.json").read_text())["items"]]


def read_state():
    st = {"labels": {}, "labeler": ""}
    if not LABELS.exists(): return st
    with open(LABELS, newline="") as fh:
        for r in csv.DictReader(fh):
            hp = (r.get("human_pass") or "").strip()
            v = hp if hp in ("0", "1") else ("u" if (r.get("unsure") or "").strip() == "1" else "")
            if v or r.get("notes"):
                st["labels"][r["item_id"]] = {"human_pass": v, "notes": r.get("notes", ""), "ts": r.get("labeled_at", ""),
                                              "labeler": r.get("labeler", "")}
    return st


def write_state(st):
    LABELS.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=LABELS.parent, prefix=".human_labels.", suffix=".csv")
    with os.fdopen(fd, "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(COLS)
        for iid in ORDER:
            L = st["labels"].get(iid, {}); v = L.get("human_pass", "")
            cid, var = META.get(iid, ("", ""))
            w.writerow([iid, cid, var, v if v in ("0", "1") else "", "1" if v == "u" else "",
                        L.get("notes", ""), L.get("labeler", ""), L.get("ts", "")])
    os.replace(tmp, LABELS)


def stats(st):
    done = sum(1 for i in ORDER if st["labels"].get(i, {}).get("human_pass") in ("0", "1", "u"))
    out = {"n": sum(1 for i in ORDER if st["labels"].get(i, {}).get("human_pass") in ("0", "1")),
           "decided": done, "total": len(ORDER), "agreement": None, "kappa": None}
    if done < len(ORDER) or not out["n"]: return out  # stay blind until every item has a decision
    from benchmark.grader_audit.agreement import evaluate
    _, items = evaluate(LABELS)
    g = [x["grader"] for x in items]; h = [x["human"] for x in items]
    if items:
        out.update(n=len(items), agreement=sum(a == b for a, b in zip(g, h))/len(items), kappa=cohen_kappa(g, h))
    return out


class Server(ThreadingHTTPServer):
    request_queue_size = 128  # default 5 resets connections under bursts from several labelers
    daemon_threads = True


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, fmt, *a): pass

    def _json(self, obj, code=200):
        b = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store"); self.send_header("Content-Length", str(len(b)))
        self.end_headers(); self.wfile.write(b)

    def do_GET(self):
        if self.path.split("?")[0] == "/labels":
            with LOCK: st = read_state(); st["stats"] = stats(st)
            return self._json(st)
        if self.path in ("/", ""):
            self.send_response(302); self.send_header("Location", PAGE); self.end_headers(); return
        return super().do_GET()

    def do_POST(self):
        if self.path.split("?")[0] != "/label": return self._json({"error": "not found"}, 404)
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        except ValueError:
            return self._json({"error": "bad json"}, 400)
        with LOCK:  # read-modify-write of the single item, so concurrent labelers never clobber each other
            st = read_state()
            iid = body.get("item_id")
            if not iid: return self._json(stats(st))  # e.g. labeler-name-only ping: nothing to persist
            if iid:
                if iid not in META: return self._json({"error": f"unknown item {iid}"}, 400)
                L = st["labels"].setdefault(iid, {"human_pass": "", "notes": ""})
                if "human_pass" in body:
                    v = str(body["human_pass"]); L["human_pass"] = v if v in ("0", "1", "u") else ""
                if "notes" in body: L["notes"] = str(body["notes"] or "")
                L["ts"] = str(body.get("ts") or "")
                if body.get("labeler"): L["labeler"] = str(body["labeler"])
            write_state(st)
            return self._json(stats(st))


def free_port(start):
    for p in range(start, start+20):
        with socket.socket() as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try: s.bind(("0.0.0.0", p)); return p
            except OSError: continue
    raise SystemExit("no free port")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--no-open", action="store_true")
    ap.add_argument("--host", default="0.0.0.0", help="0.0.0.0 = reachable from the LAN")
    a = ap.parse_args()
    port = free_port(a.port)
    if port != a.port: print(f"port {a.port} busy; using {port}")
    srv = Server((a.host, port), functools.partial(Handler, directory=str(ROOT)))
    url = f"http://127.0.0.1:{port}{PAGE}"
    try: lan = socket.gethostbyname(socket.gethostname())
    except OSError: lan = "?"
    print("Serving", ROOT, f"on {a.host}:{port}", "\nLabels ->", LABELS, "\nOpen", url,
          f"\nLAN: http://<this-mac-ip>:{port}{PAGE}?lang=ar|fr|pl&name=NAME (hostname resolves to {lan})", flush=True)
    if not a.no_open: threading.Timer(0.5, webbrowser.open, [url]).start()
    try: srv.serve_forever()
    except KeyboardInterrupt: pass
    return 0


if __name__ == "__main__": raise SystemExit(main())
