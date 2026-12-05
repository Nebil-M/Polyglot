"""Shared helpers for the grader audit (human sheet, agreement, LLM judge)."""
import json
import math
from pathlib import Path

from benchmark.voice_report import dataset_dir
from benchmark.voice_run import caller_turns
from benchmark.wer_vs_fidelity import (call_dir, case_of, dataset, failure_mode, load_rows,
                                       reference_turn, scored, submissions)

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
TURN_NAMES = ("setup", "switch (critical)", "finish")


def key(row):
    return f"{dataset_dir(Path(row['_runs'])).name}/{row['system']}/{row['case_id']}/{row['variant']}"


def rows_by_key(rows):
    return {key(r): r for r in rows}


def rel(path, start=HERE):
    import os
    return os.path.relpath(path, start)


def english_reference(row):
    ds = dataset(row["_runs"]); case = case_of(row)
    return caller_turns(ds["data"], case, "english")


def caller_audio(row, turn):
    ds = dataset(row["_runs"])
    return ds["dir"]/"audio"/row["case_id"]/row["variant"]/f"{turn}.wav"


def cohen_kappa(a, b):
    """Binary Cohen's kappa for two equal-length 0/1 lists."""
    n = len(a)
    if not n: return float("nan")
    po = sum(x == y for x, y in zip(a, b))/n
    pa, pb = sum(a)/n, sum(b)/n
    pe = pa*pb+(1-pa)*(1-pb)
    return 1.0 if pe == 1 else (po-pe)/(1-pe)


def kappa_ci(a, b, n=2000, seed=0):
    import random
    rng = random.Random(seed); vals = []
    idx = list(range(len(a)))
    for _ in range(n):
        s = [idx[rng.randrange(len(idx))] for _ in idx]
        k = cohen_kappa([a[i] for i in s], [b[i] for i in s])
        if k == k: vals.append(k)
    vals.sort()
    if not vals: return float("nan"), float("nan")
    return vals[int(.025*len(vals))], vals[min(len(vals)-1, int(.975*len(vals)))]


def confusion(a, b):
    """a = reference (deterministic), b = other. Returns dict of counts."""
    return {"both_pass": sum(x and y for x, y in zip(a, b)),
            "both_fail": sum((not x) and (not y) for x, y in zip(a, b)),
            "grader_pass_other_fail": sum(x and not y for x, y in zip(a, b)),
            "grader_fail_other_pass": sum((not x) and y for x, y in zip(a, b))}
