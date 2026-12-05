"""Slim, tracked copies of scored calls so reports regenerate from a fresh clone.

Copies score.json (+ submissions.json) of every scored hard call and result.json of every
revenue-state call (no events, no audio) to benchmark/runs_slim/<dataset>/<system>/[trial-N/]...
Superseded calls are skipped. Run after any new calls: python -m benchmark.make_slim
"""
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT/"runs_slim"
SOURCES = {"hard": ("hard_runs", ("score.json", "submissions.json")),
           "hard_v3": ("hard_v3_runs", ("score.json", "submissions.json")),
           "hard_v3b": ("hard_v3b_runs", ("score.json", "submissions.json")),
           "hard_v4": ("hard_v4_runs", ("score.json", "submissions.json")),
           "revenue_state": ("revenue_state_runs", ("result.json",))}


def main():
    if OUT.exists(): shutil.rmtree(OUT)
    n = 0
    for name, (runs, files) in SOURCES.items():
        src = ROOT/runs
        if not src.exists(): continue
        for first in files[:1]:
            for p in src.rglob(first):
                rel = p.relative_to(src)
                if "superseded" in rel.parts: continue
                for f in files:
                    if (p.parent/f).exists():
                        dest = OUT/name/rel.parent/f
                        dest.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copyfile(p.parent/f, dest); n += 1
    print("runs_slim:", n, "files")


if __name__ == "__main__": main()
