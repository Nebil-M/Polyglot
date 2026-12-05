"""Per-group means from `valk run results RUN_ID --output r.json` (Valkyrie's run-level metrics
average group keys over ALL tasks, so variant/<v> etc. there are diluted; this divides by group size).
Usage: python3 valkyrie/summarize.py r.json"""
import json, sys
from collections import defaultdict
rows = json.load(open(sys.argv[1]))["evaluation_results"].values()
acc = defaultdict(list)
for r in rows:
    for k, v in (r.get("rewards") or {}).items(): acc[k].append(v)
print(f"tasks graded: {len(rows)}")
for k in sorted(acc): print(f"{k:45s} {sum(acc[k])/len(acc[k]):.3f}  (n={len(acc[k])})")
