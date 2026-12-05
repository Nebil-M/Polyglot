#!/usr/bin/env python3
"""Publication figures for the Polyglot benchmark.

Read-only: this script only READS benchmark result files and writes
demo/figures/*.png (200 dpi), *.svg, failure_taxonomy.csv, cards.html,
figures_data.json and README.md. It never calls a model API.

Inputs (all optional; a figure whose input is missing is skipped):
  benchmark/leaderboard/results.json      unified leaderboard (strict all-pass per call over the
                                          exact-value, semantic and revenue-CRM slices)
  benchmark/exact_results/results.json    combined exact-value report, v3 + v3b (+ v4) (preferred)
  benchmark/hard_v3_results/results.json  v3 report (fallback)
  benchmark/hard_results/results.json     v2 report (supplementary heatmap)
  benchmark/revenue_state_results/results.json  revenue CRM-state slice
  benchmark/<dataset>/cases.json + analysis.json  case text, headline exclusions
  benchmark/<dataset>_runs/<system>/[trial-N/]calls/<case>/<variant>/submissions.json

Headline numbers replicate benchmark/hard_report.py: trial 1, complete
english/mixed/intra/native quadruples with status ok, minus cases tagged with a
phenomenon in the dataset's analysis.json `headline_exclude_phenomena`
(v3: relative_date). Systems are auto-discovered from the results file.

    ../.polyglot-venv/bin/python benchmark/make_figures.py
"""
import argparse
import csv
import html
import json
import math
import re
import sys
import textwrap
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap, ListedColormap  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import FancyBboxPatch, Patch, Rectangle  # noqa: E402

try:
    import arabic_reshaper
    from bidi import get_display     # python-bidi >= 0.5 (Rust core, supports isolates)
except ImportError:  # cards still render, Arabic just won't be shaped
    arabic_reshaper = get_display = None

BENCH = Path(__file__).resolve().parent
REPO = BENCH.parent
OUT = REPO/"demo"/"figures"
VARIANTS = ("english", "mixed", "intra", "native")
FINAL_TURN = 2                       # scorer (hard_run.evaluate_submissions) only accepts turn 2
TOOL = "submit_polyglot_handoff"
V3_CANDIDATES = (BENCH/"exact_results", BENCH/"hard_v3_results")
V2_DIR = BENCH/"hard_results"
REVENUE = BENCH/"revenue_state_results"/"results.json"
REVENUE_RUNS = BENCH/"revenue_state_runs"
LEADERBOARD = BENCH/"leaderboard"/"results.json"

COND_LABEL = {"english": "English", "mixed": "Mixed", "intra": "Intra", "native": "Native"}
COND_DESC = {"english": "all English", "mixed": "critical turn\nin L2",
             "intra": "switch inside\ncritical turn", "native": "all turns\nin L2"}

# Okabe–Ito colour-blind-safe palette.
OI = {"black": "#000000", "orange": "#E69F00", "sky": "#56B4E9", "green": "#009E73",
      "yellow": "#F0E442", "blue": "#0072B2", "vermillion": "#D55E00", "purple": "#CC79A7",
      "grey": "#999999"}
# Fixed per-system colours so a newly added system never recolours the others.
FIXED_COLORS = {"gemini-live-gemini-3.8-live": OI["blue"], "gemini-live-gemini-4-live": OI["vermillion"],
                "deepgram-agent-gpt-4.1-mini": OI["green"],
                "gemini-live-gemini-3.1-flash-live-preview": OI["purple"]}
SPARE_COLORS = [OI["orange"], OI["sky"], OI["black"], OI["yellow"]]


def system_color(system, all_systems=()):
    if system in FIXED_COLORS:
        return FIXED_COLORS[system]
    extra = sorted(s for s in all_systems if s not in FIXED_COLORS and not is_text(s))
    return SPARE_COLORS[extra.index(system) % len(SPARE_COLORS)] if system in extra else OI["grey"]

# Single-hue luminance ramp (colour-blind safe and greyscale safe): darker = higher pass rate.
PASS_CMAP = LinearSegmentedColormap.from_list("pass", ["#f7fbff", "#c6dbef", "#6baed6", "#2171b5", "#08306b"])

plt.rcParams.update({
    "font.family": ["Arial", "DejaVu Sans"],   # DejaVu = fallback glyphs (Arabic, Polish)
    "font.size": 15, "axes.titlesize": 17, "axes.labelsize": 16,
    "xtick.labelsize": 14, "ytick.labelsize": 14, "legend.fontsize": 14,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.titleweight": "bold", "axes.titlelocation": "left",
    "figure.dpi": 100, "savefig.dpi": 200, "savefig.bbox": "tight", "savefig.pad_inches": 0.15,
    "svg.hashsalt": "polyglot", "svg.fonttype": "path",
    "figure.facecolor": "white", "axes.facecolor": "white",
})

# ---------------------------------------------------------------------------
# Failure taxonomy. Rules are applied IN ORDER to every failed target field
# (a target field whose check is not "correct"); the first matching rule wins.
# ---------------------------------------------------------------------------
TAXONOMY_RULES = [
    ("missing_submission", "missing submission",
     "No submit_polyglot_handoff call at all in submissions.json."),
    ("protocol_failure", "protocol failure",
     "A submission exists but the scorer rejects it: a call before the final turn (premature), "
     "more than one call, or arguments not in the required record_json shape (malformed). "
     "The CSV records whether the rejected arguments held the right value."),
    ("value_omitted", "value omitted (null)",
     "One valid submission, but the target field is null or absent although the caller stated it."),
    ("dropped_correction", "dropped correction",
     "Submitted value equals the pre-correction value the caller explicitly retracted "
     "(per-case SUPERSEDED table in benchmark/make_figures.py, read off the English script)."),
    ("spliced_repair", "repair spliced onto old value",
     "Digit/ID value longer than expected that contains the retracted (or expected) value plus "
     "extra repair digits, e.g. 0553184479 + 449497: the old value was extended, not replaced."),
    ("unit_currency_scale", "wrong unit / currency / scale",
     "Currency field wrong (e.g. USD for EGP), or an amount off by an exact power of ten "
     "(4250 for 42500)."),
    ("wrong_date", "wrong date (not a retracted one)",
     "Date wrong and not a retracted value; subtype date_anchor when the year differs "
     "(resolved against the model's real clock rather than the policy's 'today')."),
    ("digit_corruption", "digit corruption",
     "Digit-bearing value (phone, account ID, amount, seats, percent) whose digits match no value "
     "spoken in the call (neither expected nor retracted), e.g. 250,000 -> 2501000."),
    ("other_wrong_value", "other wrong value",
     "Anything else (wrong enum, value copied from another field, ...)."),
]
TAX_LABEL = {k: lab for k, lab, _ in TAXONOMY_RULES}
TAX_COLOR = {"dropped_correction": OI["vermillion"], "spliced_repair": OI["orange"],
             "digit_corruption": OI["purple"], "unit_currency_scale": OI["sky"],
             "wrong_date": OI["yellow"], "value_omitted": OI["green"],
             "protocol_failure": OI["blue"], "missing_submission": OI["black"],
             "other_wrong_value": OI["grey"]}

# Values the caller said and then retracted, per case and field (read off the
# English script in benchmark/<dataset>/cases.json; relative dates resolved
# against the policy's "today" = 2027-03-15). Cases not listed here simply
# cannot be classified as dropped_correction; the script warns about them.
SUPERSEDED = {
    # polyglot-hard-v3-exact
    "x-phone-digit-repair-ar-gulf": {"contact_phone": ["0553184479"]},
    "x-egp-budget-discount-ar-egyptian": {"currency": ["USD"]},
    "x-relative-date-ar-levantine": {"close_date": ["2027-03-17"]},      # "day after tomorrow"
    "x-account-id-repair-ar-msa": {"account_id": ["GR4096"]},
    "x-phone-vigesimal-fr": {"contact_phone": ["0678910422"]},
    "x-pending-budget-seats-fr": {"seats": [77]},
    "x-absolute-date-repair-fr": {"close_date": ["2027-03-23"]},
    "x-fifteen-not-fifty-fr": {"discount_percent": [50]},
    "x-phone-hundreds-pl": {"contact_phone": ["612340567"]},
    "x-zloty-budget-pl": {"currency": ["EUR"]},
    "x-weekday-shift-pl": {"close_date": ["2027-03-18"]},                # "this Thursday"
    "x-old-vs-new-account-pl": {"account_id": ["OL5118"]},
    # polyglot-hard-v3b-exact
    "y-sar-budget-repair-ar-gulf": {"budget_amount": [120000]},
    "y-new-line-phone-ar-egyptian": {"contact_phone": ["01012243958"]},
    "y-seats-discount-ar-levantine": {"discount_percent": [10]},
    "y-signing-date-ar-msa": {"close_date": ["2027-04-24"]},
    "y-budget-now-approved-fr": {"budget_status": ["pending"]},
    "y-account-vigesimal-fr": {"account_id": ["QR9775"]},
    "y-seats-revision-discount-fr": {"seats": [180]},
    "y-dirham-budget-fr": {"currency": ["EUR"]},
    "y-fifteen-vs-fifty-seats-pl": {"seats": [150]},
    "y-middle-group-phone-pl": {"contact_phone": ["501230456"]},
    "y-signing-date-pl": {"close_date": ["2027-04-30"]},
    "y-pending-board-pl": {},
    # polyglot-hard-v4-stacked (several corrections per critical turn; read off the English script)
    "z-account-seats-budget-ar-gulf": {"account_id": ["NR5831"], "seats": [40, 45]},
    "z-phone-discount-date-ar-egyptian": {"contact_phone": ["01154722091"], "discount_percent": [50],
                                          "close_date": ["2027-06-09"]},
    "z-seats-dirham-pending-ar-levantine": {"seats": [70], "budget_amount": [340000]},
    "z-account-phone-ar-msa": {"account_id": ["GH2090"], "contact_phone": ["0507713682"]},
    "z-phone-seats-vigesimal-fr": {"contact_phone": ["0697718099"], "seats": [96]},
    "z-budget-discount-date-fr": {"discount_percent": [12], "close_date": ["2027-05-07"]},
    "z-letters-account-phone-fr": {"account_id": ["GJ8615"]},
    "z-currency-amount-pending-fr": {"currency": ["USD"]},
    "z-phone-seats-pl": {"contact_phone": ["604817229"], "seats": [120]},
    "z-budget-discount-date-pl": {"discount_percent": [9], "close_date": ["2027-06-21"]},
    "z-letters-account-phone-pl": {"account_id": ["KW7340"]},
    "z-approval-withdrawn-amount-pl": {"budget_amount": [44000], "budget_status": ["approved"]},
}

# Example cards: (system, case, variant, field, submitted value that MUST be in
# the raw score.json AND submissions.json, highlight override, headline).
CARDS = [
    {"system": "gemini-live-gemini-3.8-live", "case": "x-phone-digit-repair-ar-gulf", "variant": "intra",
     "field": "contact_phone", "submitted": "0553184479", "require_text_control_pass": True,
     "headline": "Mid-sentence Gulf-Arabic digit repair vanishes; the same words as text pass"},
    {"system": "deepgram-agent-gpt-4.1-mini", "case": "x-egp-budget-discount-ar-egyptian",
     "variant": "intra", "field": "budget_amount", "submitted": 2501000,
     "headline": "Egyptian “two hundred and fifty thousand” becomes 2501000"},
    {"system": "gemini-live-gemini-3.8-live", "case": "x-phone-vigesimal-fr", "variant": "english",
     "field": "contact_phone", "submitted": "0678910422",
     "highlight": "Sorry, not seventy-eight: sixty-eight.",
     "headline": "Even in English: “not seventy-eight: sixty-eight” is heard as “not 7868”"},
    {"system": "deepgram-agent-gpt-4.1-mini", "case": "x-phone-digit-repair-ar-gulf", "variant": "mixed",
     "field": "contact_phone", "submitted": "0553184479449497",
     "headline": "Gulf-Arabic digit repair is appended, not applied"},
]
# Revenue CRM-state cards: verified against result.json (final_state + tool-call trace) AND the row in
# benchmark/revenue_state_results/results.json. `touched` = (opportunity, field, value) that must appear in a
# tool call and in the final CRM state although gold leaves it untouched.
REVENUE_CARDS = [
    {"system": "deepgram-agent-gpt-4.1-mini", "case": "hard-revenue-sister-account-pl", "variant": "intra",
     "touched": ("OPP-102", "seats", 95), "check": "wrong_account_attempt",
     "headline": "Heard it right, wrote the sister company's 95 seats onto the distractor OPP-102"},
]
# v4 (stacked corrections) cards are added only if the run exists and the raw JSON matches. If the main
# results file does not contain v4 yet, the row is read from the per-call score.json (flagged in the card).
V4_CARDS = [
    {"system": "gemini-live-gemini-4-live", "case": "z-phone-discount-date-ar-egyptian", "variant": "intra",
     "field": "close_date", "submitted": "2027-06-09", "require_text_control_pass": True, "list_other_fails": True,
     "headline": "v4 stacked repairs: Arabic “make it the 19th” and the phone fix both vanish"},
]

WARNINGS = []
DATA = {}          # every number plotted, dumped to figures_data.json
MADE = []          # (name, source, caption) for README.md


def warn(msg):
    WARNINGS.append(msg)
    print("warning:", msg, file=sys.stderr)


def load_json(p):
    try:
        return json.loads(Path(p).read_text())
    except (OSError, ValueError):
        return None


def rel(p):
    try:
        return str(Path(p).resolve().relative_to(REPO))
    except ValueError:
        return str(p)


# ---------------------------------------------------------------------------
# Loading
# ---------------------------------------------------------------------------
def dataset_index():
    """case_id -> dataset info, for every benchmark/<dataset>/cases.json."""
    idx = {}
    for cases in sorted(BENCH.glob("*/cases.json")):
        data = load_json(cases)
        if not isinstance(data, dict) or not isinstance(data.get("cases"), list):
            continue
        d = cases.parent
        analysis = load_json(d/"analysis.json") or {}
        for c in data["cases"]:
            if isinstance(c, dict) and "id" in c:
                idx.setdefault(c["id"], {
                    "case": c, "data": data, "version": data.get("version", d.name), "dir": d,
                    "runs": d.with_name(d.name+"_runs"),
                    "exclude": set(analysis.get("headline_exclude_phenomena") or []),
                    "reason": analysis.get("reason")})
    return idx


def load_report(results_dir, idx):
    rows = load_json(results_dir/"results.json")
    if not isinstance(rows, list):
        return None
    for r in rows:
        r.setdefault("trial", 1)
        info = idx.get(r["case_id"])
        r["_info"] = info
        r["_excluded"] = bool(info and info["exclude"] & set(r.get("phenomena") or []))
    name = None
    rep = results_dir/"REPORT.md"
    if rep.exists():
        m = re.match(r"#\s*(.+?)\s+system comparison", rep.read_text().splitlines()[0])
        name = m and m.group(1)
    if not name:
        name = " + ".join(sorted({r["_info"]["version"] for r in rows if r["_info"]})) or results_dir.name
    excl = sorted({p for r in rows if r["_info"] for p in r["_info"]["exclude"]})
    return {"rows": rows, "name": name, "dir": results_dir, "exclude": excl,
            "n_excluded_cases": len({r["case_id"] for r in rows if r["_excluded"]})}


def is_text(s):
    return s.startswith("text-control-")


def manifest(system, rows):
    for r in rows:
        if r["system"] == system and r["_info"]:
            m = load_json(r["_info"]["runs"]/system/"manifest.json")
            if m:
                return m
    return {}


def kind(system, rows=()):
    if is_text(system):
        return "text input"
    prov = manifest(system, rows).get("provider", "")
    if prov == "GeminiLive" or system.startswith("gemini-live-"):
        return "native speech-to-speech"
    if prov.startswith("Deepgram") or system.startswith(("deepgram", "eleven")):
        return "cascade (ASR → LLM → TTS)"
    return "voice"


def _title_model(s):
    words = []
    for t in s.split("-"):
        words.append("GPT" if t == "gpt" else t if t[:1].isdigit() else t.capitalize())
    return " ".join(words)


def pretty(system):
    if is_text(system):
        return _title_model(system[len("text-control-"):]) + " (text)"
    if system.startswith("gemini-live-"):
        return _title_model(system[len("gemini-live-"):])
    if system.startswith("deepgram-agent-"):
        return "Deepgram Agent (" + system[len("deepgram-agent-"):].replace("gpt", "GPT") + ")"
    return system


def order_systems(systems, rows):
    def key(s):
        k = kind(s, rows)
        return (is_text(s), 0 if k.startswith("native") else 1, s)
    return sorted(systems, key=key)


def quadruples(rows, trial=1):
    by = defaultdict(dict)
    for r in rows:
        if r["trial"] == trial and r["status"] == "ok":
            by[(r["system"], r["case_id"])][r["variant"]] = r
    return {k: v for k, v in by.items() if set(v) >= set(VARIANTS)}


def headline_quads(rows, trial=1):
    return {k: v for k, v in quadruples(rows, trial).items() if not v["english"]["_excluded"]}


def cell_counts(quads, system, variant, key="target_pass"):
    rs = [t[variant] for (s, _), t in quads.items() if s == system]
    return sum(bool(r[key]) for r in rs), len(rs)


def wilson(k, n, z=1.959963984540054):
    if n == 0:
        return float("nan"), float("nan")
    p = k/n
    d = 1+z*z/n
    c = (p+z*z/(2*n))/d
    h = z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return max(0.0, c-h), min(1.0, c+h)


def text_control_for(system, systems):
    texts = [s for s in systems if is_text(s)]
    if not texts:
        return None
    model = system.split("-", 2)[-1] if system.startswith("gemini-live-") else None
    for t in texts:
        if model and t == "text-control-"+model:
            return t
    return texts[0]


def save(fig, name, source, caption):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT/f"{name}.png", dpi=200, metadata={"Software": None})
    fig.savefig(OUT/f"{name}.svg", metadata={"Date": None})
    plt.close(fig)
    MADE.append((name, source, caption))
    print("wrote", rel(OUT/f"{name}.png"), "+ .svg")


def footer(fig, text, y=-0.02):
    fig.text(0.01, y, text, ha="left", va="top", fontsize=12.5, color="#444444", wrap=True)


def subtitle(rep, n_text):
    ex = (f"headline: {rep['n_excluded_cases']} {'/'.join(rep['exclude'])} case(s) excluded"
          if rep["exclude"] and rep["n_excluded_cases"] else "headline (no exclusions)")
    return f"{rep['name']}  ·  {ex}  ·  trial 1  ·  {n_text}"


# ---------------------------------------------------------------------------
# Figure 1: heatmap
# ---------------------------------------------------------------------------
def fig_heatmap(rep, name, title, caption):
    rows = rep["rows"]
    quads = headline_quads(rows)
    systems = order_systems({s for s, _ in quads}, rows)
    voice = [s for s in systems if not is_text(s)]
    texts = [s for s in systems if is_text(s)]
    if not voice:
        warn(f"{name}: no complete quadruples; skipped")
        return
    cells = {s: {v: cell_counts(quads, s, v) for v in VARIANTS} for s in systems}
    DATA[name] = {"dataset": rep["name"], "source": rel(rep["dir"]/"results.json"),
                  "cells": {s: {v: {"k": k, "n": n, "rate": k/n if n else None}
                                for v, (k, n) in cells[s].items()} for s in systems}}
    nv, nt = len(voice), len(texts)
    fig = plt.figure(figsize=(12.5, 1.15*nv + (1.15*nt + 0.55 if nt else 0) + 2.6))
    gs = fig.add_gridspec(3 if nt else 1, 1, height_ratios=[nv, 0.42, nt] if nt else [1],
                          hspace=0.0, left=0.30, right=0.97, top=0.80, bottom=0.12)

    def draw(ax, syss, cmap, vmax, text_row=False):
        mat = [[(lambda kn: kn[0]/kn[1] if kn[1] else float("nan"))(cells[s][v]) for v in VARIANTS]
               for s in syss]
        im = ax.imshow(mat, cmap=cmap, vmin=0, vmax=vmax, aspect="auto")
        for i, s in enumerate(syss):
            for j, v in enumerate(VARIANTS):
                k, n = cells[s][v]
                rate = k/n if n else None
                if text_row:
                    col = "#333333"
                else:
                    col = "white" if rate is not None and rate >= 0.55 else "black"
                ax.text(j, i-0.13, f"{k}/{n}", ha="center", va="center", fontsize=17,
                        fontweight="bold", color=col)
                ax.text(j, i+0.24, "-" if rate is None else f"{100*rate:.0f}%", ha="center",
                        va="center", fontsize=14, color=col)
        ax.set_yticks(range(len(syss)))
        ax.set_yticklabels([f"{pretty(s)}\n{kind(s, rows)}" for s in syss], fontsize=14)
        ax.set_xticks([])
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.set_xticks([x-0.5 for x in range(1, 4)], minor=True)
        ax.set_yticks([y-0.5 for y in range(1, len(syss))], minor=True)
        ax.grid(which="minor", color="white", linewidth=3)
        ax.tick_params(which="both", length=0)
        return im

    ax = fig.add_subplot(gs[0])
    im = draw(ax, voice, PASS_CMAP, 1.0)
    ax.xaxis.tick_top()
    ax.set_xticks(range(4))
    ax.set_xticklabels([f"{COND_LABEL[v]}\n{COND_DESC[v]}" for v in VARIANTS], fontsize=14)
    ax.tick_params(axis="x", which="major", length=0, pad=6)
    for lab, v in zip(ax.get_xticklabels(), VARIANTS):
        lab.set_fontweight("bold" if v == "intra" else "normal")
    if nt:
        axt = fig.add_subplot(gs[2])
        draw(axt, texts, ListedColormap(["#f4f4f4"]), 1.0, text_row=True)
        axt.set_yticklabels([f"text control (not voice)\n{pretty(s)}, gold caller text"
                             for s in texts], fontsize=14, style="italic")
        axt.add_patch(Rectangle((-0.5, -0.5), 4, nt, fill=False, ls=(0, (5, 3)), lw=2,
                                ec="#555555", clip_on=False))
    cax = fig.add_axes([0.30, 0.055, 0.67, 0.022])
    cb = fig.colorbar(im, cax=cax, orientation="horizontal")
    cb.set_label("voice: target-field pass rate", fontsize=14)
    cb.set_ticks([0, .25, .5, .75, 1])
    cb.set_ticklabels(["0%", "25%", "50%", "75%", "100%"])
    cb.outline.set_visible(False)
    ns = sorted({n for s in systems for _, n in cells[s].values()})
    fig.suptitle(title, x=0.01, y=0.985, ha="left", fontsize=20, fontweight="bold")
    fig.text(0.01, 0.925, subtitle(rep, "n = " + "/".join(map(str, ns)) +
                                   " cases per cell (k/n shown)"), fontsize=13.5, color="#444444")
    save(fig, name, rel(rep["dir"]/"results.json"), caption)


# ---------------------------------------------------------------------------
# Figure 2: condition profile with Wilson CIs
# ---------------------------------------------------------------------------
def fig_condition_profile(rep):
    rows = rep["rows"]
    quads = headline_quads(rows)
    systems = order_systems({s for s, _ in quads}, rows)
    voice = [s for s in systems if not is_text(s)]
    if not voice:
        return
    ncol = min(len(voice), 4)
    nrow = math.ceil(len(voice)/ncol)
    fig, axes = plt.subplots(nrow, ncol, figsize=(4.6*ncol, 4.9*nrow+1.3), sharey=True, squeeze=False)
    DATA["condition_profile"] = {"dataset": rep["name"], "ci": "Wilson 95%", "systems": {}}
    x = list(range(4))
    for i, s in enumerate(voice):
        ax = axes[i//ncol][i % ncol]
        tc = text_control_for(s, systems)
        if tc:
            tk = [cell_counts(quads, tc, v) for v in VARIANTS]
            ax.plot(x, [k/n if n else float("nan") for k, n in tk], color=OI["grey"], ls=(0, (4, 3)),
                    lw=2, marker="o", mfc="white", ms=7, zorder=1,
                    label=f"text control: {pretty(tc)} on the gold caller text (same in every panel)")
        kn = [cell_counts(quads, s, v) for v in VARIANTS]
        p = [k/n if n else float("nan") for k, n in kn]
        ci = [wilson(k, n) for k, n in kn]
        col = system_color(s, voice)
        ax.errorbar(x, p, yerr=[[max(0.0, pi-lo) for pi, (lo, _) in zip(p, ci)],
                              [max(0.0, hi-pi) for pi, (_, hi) in zip(p, ci)]],
                    color=col, lw=2.5, marker="o", ms=10, capsize=5, capthick=2, elinewidth=2, zorder=3)
        DATA["condition_profile"]["systems"][s] = {
            v: {"k": k, "n": n, "rate": k/n if n else None, "ci95": [round(lo, 4), round(hi, 4)]}
            for v, (k, n), (lo, hi) in zip(VARIANTS, kn, ci)}
        ax.set_xticks(x)
        ax.set_xticklabels([f"{COND_LABEL[v]}\n{k}/{n}" for v, (k, n) in zip(VARIANTS, kn)])
        ax.set_xlim(-0.4, 3.4)
        ax.set_ylim(-0.03, 1.05)
        ax.set_yticks([0, .25, .5, .75, 1])
        ax.set_yticklabels(["0%", "25%", "50%", "75%", "100%"])
        ax.grid(axis="y", color="#e5e5e5", lw=1)
        ax.set_axisbelow(True)
        ax.set_title(f"{pretty(s)}\n", fontsize=16, color=col)
        ax.text(0, 1.015, kind(s, rows), transform=ax.transAxes, fontsize=13, color="#444444", va="bottom")
        if i % ncol == 0:
            ax.set_ylabel("target-field pass rate")
    for j in range(len(voice), nrow*ncol):
        axes[j//ncol][j % ncol].axis("off")
    h, lab = axes[0][0].get_legend_handles_labels()
    ns = sorted({n for s in voice for v in VARIANTS for n in [cell_counts(quads, s, v)[1]]})
    fig.suptitle("Failure profiles across conditions (95% Wilson CI)", x=0.01, ha="left",
                 fontsize=20, fontweight="bold", y=1.0)
    fig.text(0.01, 0.935, subtitle(rep, "n = " + "/".join(map(str, ns)) + " cases per point (k/n under axis)"),
             fontsize=13.5, color="#444444")
    if h:
        fig.legend(h, lab, loc="lower left", bbox_to_anchor=(0.01, -0.06), frameon=False)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    save(fig, "condition_profile", rel(rep["dir"]/"results.json"),
         "Per-system target-field pass rate by condition with Wilson 95% CIs; dashed grey = the "
         "same dialogue given to a text model, i.e. what is lost before the audio path matters.")


# ---------------------------------------------------------------------------
# Figure 3: attribution (reasoning vs hearing) via the text-control join
# ---------------------------------------------------------------------------
def attribution(rep):
    rows = rep["rows"]
    quads = headline_quads(rows)
    systems = order_systems({s for s, _ in quads}, rows)
    lookup = {(r["system"], r["case_id"], r["variant"]): r for r in rows
              if r["trial"] == 1 and r["status"] == "ok"}
    out = {}
    for s in systems:
        if is_text(s):
            continue
        tc = text_control_for(s, systems)
        per = {v: Counter() for v in VARIANTS}
        for (sys_, cid), t in quads.items():
            if sys_ != s:
                continue
            for v in VARIANTS:
                if t[v]["target_pass"]:
                    continue
                tr = lookup.get((tc, cid, v)) if tc else None
                row = t[v]
                fields = [f for f in row.get("target_fields") or []
                          if (row.get("checks") or {}).get(f) != "correct"] or (row.get("target_fields") or [])
                if fields and classify(row, fields[0])[0] == "protocol_failure":
                    cls = "protocol"   # scorer rejected the tool call itself; neither hearing nor reasoning
                elif tr is None:
                    cls = "no_text_control"
                else:
                    cls = "reasoning" if not tr["target_pass"] else "hearing"
                per[v][cls] += 1
        n_cells = {v: cell_counts(quads, s, v)[1] for v in VARIANTS}
        out[s] = {"text_control": tc, "per_condition": {v: dict(per[v]) for v in VARIANTS},
                  "n_cells": n_cells,
                  "total": dict(sum(per.values(), Counter()))}
    return out


def fig_attribution(rep):
    att = attribution(rep)
    if not att:
        return
    rows = rep["rows"]
    DATA["attribution"] = {"dataset": rep["name"], "systems": att}
    voice = list(att)
    ncol = min(len(voice), 4)
    nrow = math.ceil(len(voice)/ncol)
    ymax = max(sum(att[s]["per_condition"][v].values()) for s in voice for v in VARIANTS)
    ymax = max(ymax, 1)
    fig, axes = plt.subplots(nrow, ncol, figsize=(4.6*ncol, 4.6*nrow+1.6), sharey=True, squeeze=False)
    segs = [("hearing", "hearing / audio path\n(text control passes)", OI["blue"], None),
            ("reasoning", "reasoning\n(text control also fails)", OI["orange"], None),
            ("protocol", "submission protocol\n(malformed/premature tool call)", "#dddddd", None),
            ("no_text_control", "no text-control run", "white", "//")]
    for i, s in enumerate(voice):
        ax = axes[i//ncol][i % ncol]
        a = att[s]
        bottom = [0]*4
        for key, lab, col, hatch in segs:
            vals = [a["per_condition"][v].get(key, 0) for v in VARIANTS]
            if not any(vals):  # (an empty bar container gives a wrongly coloured legend swatch)
                continue
            xs = [j for j in range(4) if vals[j]]
            ax.bar(xs, [vals[j] for j in xs], bottom=[bottom[j] for j in xs], color=col,
                   edgecolor="#333333" if hatch else "white", lw=1.2, hatch=hatch, width=0.68, label=lab)
            for j, (b, h) in enumerate(zip(bottom, vals)):
                if h:
                    ax.text(j, b+h/2, str(h), ha="center", va="center", fontsize=15, fontweight="bold",
                            color="white" if key == "hearing" else "black")
            bottom = [b+h for b, h in zip(bottom, vals)]
        ax.set_xticks(range(4))
        ax.set_xticklabels([f"{COND_LABEL[v]}\nn={a['n_cells'][v]}" for v in VARIANTS])
        ax.set_ylim(0, ymax+0.8)
        ax.yaxis.get_major_locator().set_params(integer=True)
        tot = a["total"]
        ax.set_title(pretty(s), fontsize=16, pad=30)
        ax.text(0, 1.02, f"{sum(tot.values())} failures: {tot.get('hearing', 0)} hearing, "
                f"{tot.get('reasoning', 0)} reasoning"
                + (f", {tot['protocol']} protocol" if tot.get("protocol") else ""), transform=ax.transAxes, fontsize=13,
                color="#444444", va="bottom")
        if i % ncol == 0:
            ax.set_ylabel("failed target cells (case × condition)")
        ax.grid(axis="y", color="#e5e5e5")
        ax.set_axisbelow(True)
    for j in range(len(voice), nrow*ncol):
        axes[j//ncol][j % ncol].axis("off")
    hs, ls = [], []
    for ax in axes.flat:
        for h, l in zip(*ax.get_legend_handles_labels()):
            if l not in ls:
                hs.append(h); ls.append(l)
    tcs = sorted({a["text_control"] for a in att.values() if a["text_control"]})
    fig.suptitle("Where voice failures come from: hearing vs reasoning", x=0.01, ha="left",
                 fontsize=20, fontweight="bold", y=1.0)
    fig.text(0.01, 0.93, subtitle(rep, "each failure joined with the text-control run on the same case × condition"),
             fontsize=13.5, color="#444444")
    fig.legend(hs, ls, loc="lower left", bbox_to_anchor=(0.01, -0.13), ncol=4, frameon=False)
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    footer(fig, "Text control = " + ", ".join(pretty(t) for t in tcs) + " given the gold caller text "
           "(no audio). For non-Gemini-3.8 systems this is a different model, so 'reasoning' means "
           "'hard even for a text model', not that system's own reasoner.", y=-0.15)
    save(fig, "attribution", rel(rep["dir"]/"results.json"),
         "Each failed voice target cell split by whether the text control (same words, no audio) "
         "also fails it (reasoning) or passes it (hearing / audio path); calls the scorer rejected "
         "for tool-call protocol are shown separately.")


# ---------------------------------------------------------------------------
# Figure 4: failure taxonomy
# ---------------------------------------------------------------------------
def call_dir(row):
    info = row["_info"]
    if not info:
        return None
    base = info["runs"]/row["system"]
    if row["trial"] > 1:
        base = base/f"trial-{row['trial']}"
    d = base/"calls"/row["case_id"]/row["variant"]
    return d if d.exists() else None


def norm(rule, v):
    if v is None or rule is None:
        return v
    if rule in ("digits", "alnum"):
        s = v if isinstance(v, str) else str(v)
        return re.sub(r"[^0-9]", "", s) if rule == "digits" else re.sub(r"[^A-Za-z0-9]", "", s).upper()
    if rule == "date":
        m = re.search(r"(?:\d{4}-)?(\d{2}-\d{2})", str(v).strip())
        return m[1] if m else str(v).strip()
    return v


def call_matches(row, d):
    """Per-call score.json agrees with the curated results row (runs may be re-run later)."""
    score = load_json(d/"score.json") or {}
    return (score.get("prediction") == row.get("prediction")
            and (score.get("user_transcripts") or {}).get("1") == row.get("switch_transcript"))


def raw_field(call, field):
    """Best-effort value of `field` from an unparseable record_json string."""
    raw = str((call.get("parameters") or {}).get("record_json", ""))
    m = re.search(r'"%s"\s*:\s*("(?:[^"\\]|\\.)*"|-?[\d.]+|null|true|false)' % re.escape(field), raw)
    if not m:
        return None, False
    try:
        return json.loads(m.group(1)), True
    except ValueError:
        return m.group(1), True


def parse_record(call):
    try:
        obj = json.loads(call["parameters"]["record_json"])
        return obj if isinstance(obj, dict) else None
    except (KeyError, TypeError, ValueError):
        return None


def as_number(v):
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, (int, float)):
        return v
    s = re.sub(r"[,\s]", "", str(v))
    try:
        return float(s)
    except ValueError:
        return None


def has_digits(v):
    return v is not None and bool(re.search(r"\d", str(v)))


def classify(row, field):
    """-> (category, subtype, submitted, detail) following TAXONOMY_RULES in order."""
    info = row["_info"] or {}
    spec = ((info.get("data") or {}).get("domains") or {}).get(row.get("domain"), {})
    rule = (spec.get("normalize") or {}).get(field)
    expected = (row.get("expected") or {}).get(field)
    exp_n = norm(rule, expected)
    d = call_dir(row)
    calls = load_json(d/"submissions.json") if d else None
    if calls is not None and not call_matches(row, d):
        warn(f"taxonomy: {rel(d)} was re-run after {row.get('_source', 'results.json')} was written; "
             "classifying from the results file only")
        calls = None
    if calls is None:  # no (consistent) per-call JSON: fall back to the curated prediction
        pred = row.get("prediction") or {}
        if not pred:
            return ("missing_submission", "empty_prediction_unverified", "<none>",
                    "no consistent submissions.json; empty prediction (no call or unparseable call)")
        calls = [{"turn": FINAL_TURN, "tool_name": TOOL, "parameters": {"record_json": json.dumps(pred)}}]
    if not calls:
        return "missing_submission", "no_tool_call", "<none>", ""
    early = [c for c in calls if c.get("turn") != FINAL_TURN]
    final = [c for c in calls if c.get("turn") == FINAL_TURN and c.get("tool_name") == TOOL]
    if early or len(final) != 1 or len(calls) != 1:
        sub = "premature" if early else "multiple_calls"
        recs = [parse_record(c) or (c.get("parameters") or {}) for c in calls]
        vals = [r.get(field) for r in recs if isinstance(r, dict)]
        return ("protocol_failure", sub, json.dumps(vals, ensure_ascii=False),
                f"turns={[c.get('turn') for c in calls]}; value_correct_in_any_call="
                f"{any(norm(rule, v) == exp_n for v in vals)}")
    rec = parse_record(final[0])
    if rec is None:
        params = final[0].get("parameters") or {}
        if "record_json" in params:
            v, found = raw_field(final[0], field)
            how = "record_json is not valid JSON"
        else:
            v, found = (params.get(field), field in params) if isinstance(params, dict) else (None, False)
            how = "fields passed as flat arguments instead of record_json"
        return ("protocol_failure", "malformed_args", json.dumps(v, ensure_ascii=False),
                f"{how}; value present={found}; value correct={found and norm(rule, v) == exp_n}")
    got = rec.get(field)
    got_n = norm(rule, got)
    shown = json.dumps(got, ensure_ascii=False)
    if got is None:
        return "value_omitted", "null" if field in rec else "absent", shown, ""
    olds = SUPERSEDED.get(row["case_id"], {}).get(field, [])
    olds_n = [norm(rule, o) for o in olds]
    if row["case_id"] not in SUPERSEDED:
        warn(f"taxonomy: case {row['case_id']} has no SUPERSEDED entry")
    same = (lambda a, b: a == b or (as_number(a) is not None and as_number(a) == as_number(b)))
    if any(same(got_n, o) for o in olds_n):
        return "dropped_correction", "", shown, f"retracted value {olds}"
    digitish = rule in ("digits", "alnum") or isinstance(expected, int)
    if digitish and has_digits(got):
        g, e = str(got_n), str(exp_n)
        if len(g) > len(e) and any(str(x) in g for x in olds_n+[exp_n] if x is not None):
            return "spliced_repair", "", shown, f"contains {[x for x in olds_n+[exp_n] if str(x) in g]}"
    if field == "currency":
        return "unit_currency_scale", "currency", shown, ""
    gn, en = as_number(got_n), as_number(exp_n)
    if gn and en and not isinstance(expected, str):
        r = math.log10(abs(gn/en)) if gn/en > 0 else 0.5
        if abs(r-round(r)) < 1e-9 and round(r) != 0:
            return "unit_currency_scale", f"scale_10^{round(r)}", shown, ""
    if rule == "date" or field.endswith("_date"):
        sub = "date_anchor" if str(got_n)[:4] != str(exp_n)[:4] else "wrong_day"
        return "wrong_date", sub, shown, ""
    spoken = {str(norm((spec.get("normalize") or {}).get(f), v))
              for f, v in (row.get("expected") or {}).items() if v is not None}
    spoken |= {str(o) for o in olds_n}
    if digitish and has_digits(got):
        if str(got_n) in spoken:
            return "other_wrong_value", "value_from_other_field", shown, ""
        return "digit_corruption", "", shown, f"spoken values {sorted(spoken)}"
    return "other_wrong_value", "", shown, ""


def taxonomy_rows(rows):
    out = []
    quad_keys = set(quadruples(rows))
    for r in sorted(rows, key=lambda r: (r["system"], r["trial"], r["case_id"], VARIANTS.index(r["variant"])
                                          if r["variant"] in VARIANTS else 9)):
        if r["status"] != "ok":
            continue
        for f in r.get("target_fields") or []:
            if (r.get("checks") or {}).get(f) == "correct" and r.get("target_pass"):
                continue
            if (r.get("checks") or {}).get(f) == "correct":
                # target zeroed by the protocol gate even though the field value is right
                cat, sub, got, det = classify(r, f)
                if cat not in ("protocol_failure", "missing_submission"):
                    continue
            else:
                cat, sub, got, det = classify(r, f)
            out.append({"system": r["system"], "trial": r["trial"], "case_id": r["case_id"],
                        "variant": r["variant"], "field": f,
                        "expected": json.dumps((r.get("expected") or {}).get(f), ensure_ascii=False),
                        "submitted": got, "check": (r.get("checks") or {}).get(f),
                        "category": cat, "subtype": sub, "detail": det,
                        "headline": (r["trial"] == 1 and not r["_excluded"]
                                     and (r["system"], r["case_id"]) in quad_keys),
                        "excluded_phenomenon": r["_excluded"],
                        "switch_transcript": r.get("switch_transcript") or ""})
    return out


def fig_taxonomy(rep):
    rows = rep["rows"]
    tax = taxonomy_rows(rows)
    OUT.mkdir(parents=True, exist_ok=True)
    cols = ["system", "trial", "case_id", "variant", "field", "expected", "submitted", "check",
            "category", "subtype", "detail", "headline", "excluded_phenomenon", "switch_transcript"]
    with open(OUT/"failure_taxonomy.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(tax)
    print("wrote", rel(OUT/"failure_taxonomy.csv"), f"({len(tax)} failed target fields)")
    head = [t for t in tax if t["headline"]]
    quads = headline_quads(rows)
    systems = order_systems({s for s, _ in quads}, rows)
    counts = {s: Counter(t["category"] for t in head if t["system"] == s) for s in systems}
    n_fields = {s: sum(len(t[v].get("target_fields") or []) for (sy, _), t in quads.items() if sy == s
                       for v in VARIANTS) for s in systems}
    DATA["failure_taxonomy"] = {"dataset": rep["name"], "headline_counts": {s: dict(c) for s, c in counts.items()},
                                "headline_target_fields_scored": n_fields,
                                "all_trial1_counts": {s: dict(Counter(t["category"] for t in tax
                                                                       if t["system"] == s and t["trial"] == 1))
                                                      for s in sorted({t["system"] for t in tax})}}
    cats = [k for k, _, _ in TAXONOMY_RULES if any(counts[s][k] for s in systems)]
    voice = [s for s in systems if not is_text(s)]
    texts = [s for s in systems if is_text(s)]
    order = voice + texts
    ypos, y = [], 0
    for s in order:
        if is_text(s) and s == texts[0] and voice:
            y += 0.6
        ypos.append(y)
        y += 1
    fig, ax = plt.subplots(figsize=(13, 0.95*len(order)+3.4))
    xmax = max([sum(counts[s].values()) for s in order] + [1])
    for s, yy in zip(order, ypos):
        left = 0
        for c in cats:
            v = counts[s][c]
            if not v:
                continue
            ax.barh(yy, v, left=left, color=TAX_COLOR[c], height=0.7, edgecolor="white", lw=1.5,
                    label=TAX_LABEL[c])
            dark = c in ("dropped_correction", "digit_corruption", "protocol_failure",
                         "missing_submission", "value_omitted")
            ax.text(left+v/2, yy, str(v), ha="center", va="center", fontsize=15, fontweight="bold",
                    color="white" if dark else "black")
            left += v
        ax.text(left+0.15, yy, f"{left} of {n_fields[s]} target fields", va="center", fontsize=13,
                color="#444444")
    ax.set_yticks(ypos)
    ax.set_yticklabels([(f"text control (not voice)\n{pretty(s)}" if is_text(s) else
                         f"{pretty(s)}\n{kind(s, rows)}") for s in order], fontsize=14)
    for lab, s in zip(ax.get_yticklabels(), order):
        if is_text(s):
            lab.set_style("italic")
    ax.invert_yaxis()
    ax.set_xlim(0, xmax*1.32+1)
    ax.xaxis.get_major_locator().set_params(integer=True)
    ax.set_xlabel("failed target fields")
    ax.grid(axis="x", color="#e5e5e5")
    ax.set_axisbelow(True)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    hs = [Patch(color=TAX_COLOR[c], label=TAX_LABEL[c]) for c in cats]
    ax.legend(handles=hs, loc="upper left", bbox_to_anchor=(0, -0.16), ncol=3, frameon=False)
    fig.suptitle("What went wrong in each failed target field", x=0.01, ha="left", fontsize=20,
                 fontweight="bold", y=1.0)
    fig.text(0.01, 0.94, subtitle(rep, "rule-based classes from submitted vs expected (see failure_taxonomy.csv)"),
             fontsize=13.5, color="#444444")
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    save(fig, "failure_taxonomy", rel(rep["dir"]/"results.json") + " + per-call submissions.json",
         "Failed target fields (one call can fail several) by rule-based failure class (dropped correction, spliced repair, "
         "digit corruption, unit/currency, ...); every row is auditable in failure_taxonomy.csv.")


# ---------------------------------------------------------------------------
# Figure 5: revenue CRM-state slice
# ---------------------------------------------------------------------------
def fig_revenue():
    data = load_json(REVENUE)
    if not isinstance(data, dict) or "rows" not in data:
        warn("revenue_state: no results; skipped")
        return
    rows = [dict(r, trial=1, _info=None) for r in data["rows"]]
    hard = load_json(BENCH/"hard"/"cases.json") or {}
    version = hard.get("version", "polyglot-hard")
    ids = sorted({r["case_id"] for r in rows})
    n_cases = len([c for c in hard.get("cases", []) if c.get("domain") == "revenue"]) or len(ids)
    systems = order_systems({r["system"] for r in rows}, rows)
    mine = {(r["system"], r["case_id"], r["variant"]): r for r in rows}
    allpass, side = {}, {}
    for s in systems:
        complete = [c for c in ids if all(mine.get((s, c, v), {}).get("status") == "ok" for v in VARIANTS)]
        allpass[s] = {v: (sum(bool(mine[(s, c, v)]["all_pass"]) for c in complete), len(complete))
                      for v in VARIANTS}
        ok = [r for r in rows if r["system"] == s and r["status"] == "ok"]
        ch = [r.get("checks") or {} for r in ok]
        side[s] = {"premature write": sum(bool(c.get("premature_action")) for c in ch),
                   "wrong record touched": sum(bool(c.get("wrong_account_attempt")) or
                                               c.get("distractors_untouched") is False for c in ch),
                   "wrong next action": sum(c.get("quote_state") is False or c.get("followup_state") is False
                                            for c in ch),
                   "_n_ok_calls": len(ok),
                   "_technical_failures": sum(r["status"] != "ok" for r in rows if r["system"] == s)}
    DATA["revenue_state"] = {"dataset": f"{version} revenue slice", "source": rel(REVENUE),
                             "all_pass": {s: {v: {"k": k, "n": n} for v, (k, n) in d.items()}
                                          for s, d in allpass.items()},
                             "side_effects": side}
    fig = plt.figure(figsize=(17, 1.25*len(systems)+3.2))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.25, 1], wspace=0.08, left=0.2, right=0.98, top=0.76, bottom=0.2)
    ax = fig.add_subplot(gs[0])
    mat = [[(k/n if n else float("nan")) for k, n in allpass[s].values()] for s in systems]
    cmap = PASS_CMAP.copy()
    cmap.set_bad("#eeeeee")
    ax.imshow(mat, cmap=cmap, vmin=0, vmax=1, aspect="auto")
    for i, s in enumerate(systems):
        for j, v in enumerate(VARIANTS):
            k, n = allpass[s][v]
            rate = k/n if n else None
            col = "white" if rate is not None and rate >= 0.55 else "black"
            ax.text(j, i-0.13, f"{k}/{n}", ha="center", va="center", fontsize=17, fontweight="bold", color=col)
            ax.text(j, i+0.24, "-" if rate is None else f"{100*rate:.0f}%", ha="center", va="center",
                    fontsize=14, color=col)
    ax.set_yticks(range(len(systems)))
    ax.set_yticklabels([f"{pretty(s)}\n{kind(s)}\n{allpass[s]['english'][1]}/{n_cases} complete cases, "
                        f"{side[s]['_n_ok_calls']} calls" for s in systems], fontsize=14)
    ax.xaxis.tick_top()
    ax.set_xticks(range(4))
    ax.set_xticklabels([COND_LABEL[v] for v in VARIANTS])
    ax.tick_params(length=0)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_xticks([x-0.5 for x in range(1, 4)], minor=True)
    ax.set_yticks([y-0.5 for y in range(1, len(systems))], minor=True)
    ax.grid(which="minor", color="white", linewidth=3)
    ax.tick_params(which="minor", length=0)
    ax.set_title("Final CRM state exactly right (all-pass)", pad=48, fontsize=16)
    ax2 = fig.add_subplot(gs[1])
    kinds = [("premature write", OI["vermillion"]), ("wrong record touched", OI["purple"]),
             ("wrong next action", OI["orange"])]
    h = 0.24
    for i, s in enumerate(systems):
        for j, (k, col) in enumerate(kinds):
            v = side[s][k]
            yy = i + (j-1)*h
            ax2.barh(yy, v, height=h*0.92, color=col, label=k if i == 0 else None)
            ax2.text(v+0.06, yy, str(v), va="center", fontsize=14, fontweight="bold")
    ax2.set_ylim(len(systems)-0.5, -0.5)
    ax2.set_yticks([])
    ax2.set_xlim(0, max([side[s][k] for s in systems for k, _ in kinds] + [1])+1.2)
    ax2.xaxis.get_major_locator().set_params(integer=True)
    ax2.set_xlabel("calls with the side effect")
    ax2.spines["left"].set_visible(False)
    ax2.grid(axis="x", color="#e5e5e5")
    ax2.set_axisbelow(True)
    ax2.set_title("Side-effect errors", pad=48, fontsize=16)
    ax2.legend(loc="upper left", bbox_to_anchor=(0, -0.12), ncol=3, frameon=False)
    fig.suptitle("Revenue CRM-state slice: does the agent leave the CRM right?", x=0.01, ha="left",
                 fontsize=20, fontweight="bold", y=0.99)
    fig.text(0.01, 0.92, f"{version} revenue slice ({n_cases} cases × 4 conditions, tool-calling CRM sandbox)  ·  "
             "all-pass over cases complete in all 4 conditions; side effects over all completed calls",
             fontsize=13.5, color="#444444")
    footer(fig, "premature write = a CRM tool call before the caller finished (turn ≠ final); wrong record = "
           "call on, or change to, a distractor opportunity; wrong next action = quote/follow-up state "
           "differs from gold.", y=0.035)
    save(fig, "revenue_state", rel(REVENUE),
         "Revenue CRM-state slice: share of calls leaving exactly the gold CRM state, plus counts of "
         "premature writes, wrong-record writes and wrong next actions.")


# ---------------------------------------------------------------------------
# Figure 7 (conditional): pass^k reliability over repeated trials
# ---------------------------------------------------------------------------
def fig_pass_k(rep):
    rows = rep["rows"]
    systems = order_systems({r["system"] for r in rows}, rows)
    res = {}
    for s in systems:
        trials = sorted({r["trial"] for r in rows if r["system"] == s})
        if len(trials) < 2:
            continue
        per = [quadruples([r for r in rows if r["system"] == s], t) for t in trials]
        elig = sorted(cid for (_, cid), t in per[0].items()
                      if not t["english"]["_excluded"] and all((s, cid) in p for p in per))
        if not elig:
            continue
        res[s] = {"k": len(trials), "cases": len(elig), "variants": {}}
        for v in VARIANTS:
            cells = [[bool(p[(s, cid)][v]["target_pass"]) for p in per] for cid in elig]
            res[s]["variants"][v] = {
                "pass_1_mean": sum(map(sum, cells))/(len(cells)*len(trials)),
                "pass_k": sum(all(c) for c in cells)/len(cells),
                "pass_k_count": sum(all(c) for c in cells), "n": len(cells)}
    if not res:
        print("pass^k: no system has ≥2 complete trials yet; figure skipped")
        return
    DATA["pass_k"] = {"dataset": rep["name"], "systems": res}
    syss = list(res)
    fig, axes = plt.subplots(1, len(syss), figsize=(4.6*len(syss)+0.5, 5.6), sharey=True, squeeze=False)
    for i, s in enumerate(syss):
        ax = axes[0][i]
        r = res[s]
        p1 = [r["variants"][v]["pass_1_mean"] for v in VARIANTS]
        pk = [r["variants"][v]["pass_k"] for v in VARIANTS]
        for j in range(4):
            ax.plot([j, j], [pk[j], p1[j]], color="#bbbbbb", lw=3, zorder=1)
        ax.scatter(range(4), p1, s=110, color="white", edgecolor=OI["blue"], lw=2.5, zorder=3,
                   label="mean per-trial pass rate (pass$^1$)")
        ax.scatter(range(4), pk, s=110, color=OI["vermillion"], zorder=4, label="pass$^k$ (passes in all k trials)")
        ax.set_xticks(range(4))
        ax.set_xticklabels([f"{COND_LABEL[v]}\n{r['variants'][v]['pass_k_count']}/{r['variants'][v]['n']}"
                            for v in VARIANTS])
        ax.set_ylim(-0.03, 1.05)
        ax.set_yticks([0, .25, .5, .75, 1])
        ax.set_yticklabels(["0%", "25%", "50%", "75%", "100%"])
        ax.grid(axis="y", color="#e5e5e5")
        ax.set_axisbelow(True)
        ax.set_title(pretty(s), fontsize=16, pad=30)
        ax.text(0, 1.02, f"k = {r['k']} trials, n = {r['cases']} cases", transform=ax.transAxes,
                fontsize=13, color="#444444", va="bottom")
        if i == 0:
            ax.set_ylabel("target-field pass rate")
    h, l = axes[0][0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower left", bbox_to_anchor=(0.01, -0.09), ncol=2, frameon=False)
    fig.suptitle("Reliability: passing once vs passing every time", x=0.01, ha="left", fontsize=20,
                 fontweight="bold", y=1.02)
    fig.text(0.01, 0.94, f"{rep['name']}  ·  headline cases with a complete ok quadruple in every trial  ·  "
             "pass$^k$ count/n under axis", fontsize=13.5, color="#444444")
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    save(fig, "pass_k", rel(rep["dir"]/"results.json"),
         "Repeated-trial reliability: mean per-trial pass rate vs pass^k (passes in every one of k trials).")


# ---------------------------------------------------------------------------
# Figure 0: unified leaderboard (benchmark/leaderboard/results.json)
# ---------------------------------------------------------------------------
DS_SHORT = {"hard": "v2", "revenue_state": None}


def load_leaderboard():
    lb = load_json(LEADERBOARD)
    if not isinstance(lb, dict) or not lb.get("systems"):
        warn("leaderboard: benchmark/leaderboard/results.json missing; leaderboard/slices skipped")
        return None
    systems = lb["systems"]
    ranked = [s for s in lb.get("ranked", []) if s in systems]
    partial = [s for s in lb.get("unranked_partial", []) if s in systems]
    voice = ranked + partial + sorted(s for s, m in systems.items()
                                      if m.get("kind") != "text" and s not in ranked + partial)
    text = sorted(s for s, m in systems.items() if m.get("kind") == "text")
    slices = []
    for key in lb.get("expected", {}):
        sl = key.split("/")[0]
        if sl not in slices:
            slices.append(sl)
    for m in systems.values():
        slices += [sl for sl in m.get("slices", {}) if sl not in slices]
    ds = defaultdict(list)
    for key, n in lb.get("expected", {}).items():
        sl, d = key.split("/", 1)
        ds[sl].append((d, n))
    return {"lb": lb, "systems": systems, "ranked": ranked, "partial": partial, "voice": voice, "text": text,
            "slices": slices, "datasets": ds}


def slice_label(L, sl, multiline=True):
    base = {"exact": "Exact value", "semantic": "Semantic", "revenue": "Revenue CRM"}.get(sl, sl)
    dss = [DS_SHORT.get(d, d.replace("hard_", "")) for d, _ in L["datasets"].get(sl, [])]
    calls = sum(n for _, n in L["datasets"].get(sl, []))
    extra = "(" + " + ".join(x for x in dss if x) + (", " if any(dss) else "") + f"{calls} calls)" if dss else ""
    return f"{base}\n{extra}" if multiline else f"{base} {extra}"


def lb_label(s, m):
    lab = pretty(s)
    if m.get("kind") == "text":
        return f"text control (not voice)\n{lab}"
    sub = kind(s)
    if not m.get("complete"):
        sub = f"partial: {m['coverage_ok']}/{m['coverage_expected']} calls, unranked"
    return f"{lab}\n{sub}"


def lb_primary(m):
    """(k, n, unit, robust?) of the Polyglot score: language-robust cases (all four conditions pass) when the
    leaderboard has them, else per-call all-pass (older leaderboard files)."""
    if m.get("robust") and m["robust"].get("n"):
        return m["robust"]["k"], m["robust"]["n"], "cases", True
    return m["all_pass"], m["n"], "calls", False


def fig_leaderboard():
    L = load_leaderboard()
    if not L:
        return
    S, voice, text = L["systems"], L["voice"], L["text"]
    order = voice + text
    robust = any(lb_primary(S[s])[3] for s in order)
    # display ranks (ties share a rank)
    ranks, prev, r = {}, None, 0
    for i, s in enumerate(L["ranked"], 1):
        key = lb_primary(S[s])[:2]
        if key != prev:
            r = i
        ranks[s] = r
        prev = key
    tied = {s for s in ranks if list(ranks.values()).count(ranks[s]) > 1}
    DATA["leaderboard"] = {"source": rel(LEADERBOARD),
                           "metric": ("Polyglot score = share of cases with strict all-pass in all four conditions; "
                                      "secondary = per-call strict all-pass" if robust else
                                      "strict all-pass per call") + "; trial 1, clean audio",
                           "ci": "Wilson 95% recomputed from k/n (per-call CI as stored in results.json)",
                           "expected_calls": L["lb"].get("expected"), "ranked": L["ranked"], "partial": L["partial"],
                           "systems": {}}
    nv = len(voice)
    ncol = max(nv, 1)
    top_h, bot_h = 0.95*len(order) + 0.6, 4.6
    H = top_h + bot_h + 4.1 + (0.3 if robust else 0)
    fig = plt.figure(figsize=(max(18, 4.5*ncol), H))
    y_top = 1 - 1.15/H
    y_mid = y_top - top_h/H
    gs1 = fig.add_gridspec(1, 1, left=0.22, right=0.64 if robust else 0.74, top=y_top, bottom=y_mid)
    gap = 1.55 if robust else 1.25
    gs = fig.add_gridspec(1, ncol, wspace=0.10, left=0.07, right=0.98, top=y_mid - gap/H,
                          bottom=y_mid - gap/H - bot_h/H)
    ax = fig.add_subplot(gs1[0, 0])
    ypos, y = [], 0
    for s in order:
        if text and s == text[0]:
            y += 0.55
        ypos.append(y)
        y += 1
    for s, yy in zip(order, ypos):
        m = S[s]
        k, n, unit, _ = lb_primary(m)
        p = k/n
        lo, hi = wilson(k, n)
        ck, cn = m["all_pass"], m["n"]
        clo, chi = m.get("ci95") or wilson(ck, cn)
        col = system_color(s, voice)
        if robust:
            ax.plot([ck/cn], [yy], marker="|", ms=30, mew=3.5, color="#111111", zorder=5, ls="none",
                    label="top panel: per-call strict all-pass (secondary metric)" if s == order[0] else None)
        if m.get("kind") == "text":
            ax.errorbar([p], [yy], xerr=[[p-lo], [hi-p]], fmt="D", ms=15, mfc="white", mec="#555555", mew=2.5,
                        ecolor="#555555", elinewidth=2.5, capsize=7, capthick=2.5, zorder=4)
        else:
            ax.barh(yy, p, height=0.66, color=col, alpha=1 if m.get("complete") else 0.45,
                    hatch=None if m.get("complete") else "//", edgecolor="white" if m.get("complete") else col,
                    lw=1.5 if m.get("complete") else 0)
            ax.errorbar([p], [yy], xerr=[[p-lo], [hi-p]], fmt="none", ecolor="#222222", elinewidth=2.2,
                        capsize=7, capthick=2.2, zorder=4)
        rk = (f"#{ranks[s]}{' (tie)' if s in tied else ''}  " if s in ranks else "")
        sec = f"     {ck/cn:.3f}  ({ck}/{cn})" if robust else ""
        ax.text(1.02, yy, f"{rk}{p:.3f}  [{lo:.2f}, {hi:.2f}]   {k}/{n}{sec}", va="center", ha="left",
                fontsize=15, fontweight="bold" if s in ranks else "normal",
                color="#111111" if m.get("complete") or m.get("kind") == "text" else "#555555",
                transform=ax.get_yaxis_transform())
        DATA["leaderboard"]["systems"][s] = {
            "kind": m.get("kind"), "rank": ranks.get(s), "polyglot_score": {"k": k, "n": n, "unit": unit, "rate": p,
                                                                                "ci95": [round(lo, 4), round(hi, 4)]},
            "per_call_all_pass": {"k": ck, "n": cn, "rate": ck/cn, "ci95": [round(clo, 4), round(chi, 4)]},
            "coverage": f"{m['coverage_ok']}/{m['coverage_expected']}",
            "complete": m.get("complete"), "slices": m.get("slices"),
            "variants": {v: dict(m["variants"][v], rate=(m["variants"][v]["k"]/m["variants"][v]["n"]
                                                         if m["variants"][v]["n"] else None),
                                 ci95=[round(x, 4) for x in wilson(m["variants"][v]["k"], m["variants"][v]["n"])])
                         for v in VARIANTS if v in m.get("variants", {})}}
    ax.set_yticks(ypos)
    ax.set_yticklabels([lb_label(s, S[s]) for s in order], fontsize=14)
    for lab, s in zip(ax.get_yticklabels(), order):
        if S[s].get("kind") == "text" or not S[s].get("complete"):
            lab.set_style("italic")
            lab.set_color("#555555")
    ax.invert_yaxis()
    ax.set_xlim(0, 1)
    ax.set_xticks([0, .2, .4, .6, .8, 1])
    ax.set_xticklabels(["0%", "20%", "40%", "60%", "80%", "100%"])
    ax.grid(axis="x", color="#e5e5e5")
    ax.set_axisbelow(True)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    if robust:
        ax.set_xlabel("Polyglot score = share of cases passed strictly in ALL four conditions\n"
                      "(strict = every scored field + next action + one final-turn submission; untargeted free-text names "
                      "ignored; revenue: exact CRM state)")
        ax.set_title("Polyglot score: language-robust cases (95% Wilson CI)", fontsize=16, loc="left")
        ax.text(1.02, 1.0, "rank  score  [95% CI]   cases      per call", transform=ax.transAxes, fontsize=13.5,
                color="#555555", va="bottom", ha="left")
    else:
        ax.set_xlabel("Polyglot score = calls passed strictly (all fields + action + one final-turn submission)")
        ax.set_title("Polyglot score (95% Wilson CI)", fontsize=16, loc="left")
        ax.text(1.02, 1.0, "rank  score  [95% CI]   k/n", transform=ax.transAxes, fontsize=13.5, color="#555555",
                va="bottom", ha="left")
    # small multiples: per-condition all-pass
    tc = text[0] if text else None
    for i, s in enumerate(voice):
        axs = fig.add_subplot(gs[0, i])
        m = S[s]
        col = system_color(s, voice)
        x = list(range(4))
        if tc:
            tk = [(S[tc]["variants"][v]["k"], S[tc]["variants"][v]["n"]) for v in VARIANTS]
            axs.plot(x, [k/n if n else float("nan") for k, n in tk], ls=(0, (4, 3)), color="#777777", lw=1.8,
                     marker="D", ms=9, mfc="white", mec="#555555", mew=2, zorder=2,
                     label=f"text control ({pretty(tc)} given the gold caller text; not voice; no revenue slice)")
        kn = [(m["variants"][v]["k"], m["variants"][v]["n"]) for v in VARIANTS]
        p = [k/n if n else float("nan") for k, n in kn]
        ci = [wilson(k, n) for k, n in kn]
        axs.errorbar(x, p, yerr=[[max(0.0, a-lo) for a, (lo, _) in zip(p, ci)],
                                 [max(0.0, hi-a) for a, (_, hi) in zip(p, ci)]],
                     color=col, lw=2.5, marker="o", ms=10, capsize=5, capthick=2, elinewidth=2, zorder=3,
                     alpha=1 if m.get("complete") else 0.6)
        axs.set_xticks(x)
        axs.set_xticklabels([f"{COND_LABEL[v]}\n{k}/{n}" for v, (k, n) in zip(VARIANTS, kn)], fontsize=13)
        axs.set_xlim(-0.4, 3.4)
        axs.set_ylim(0.0, 1.05)
        axs.set_yticks([0, .25, .5, .75, 1])
        axs.set_yticklabels(["0%", "25%", "50%", "75%", "100%"] if i == 0 else [])
        axs.grid(axis="y", color="#e5e5e5")
        axs.set_axisbelow(True)
        axs.set_title(pretty(s) + ("" if m.get("complete") else " (partial)"), fontsize=15, color=col)
        if i == 0:
            axs.set_ylabel("all-pass by condition")
            h, lab = axs.get_legend_handles_labels()
    ns = sorted({S[s]["variants"][v]["n"] for s in voice for v in VARIANTS if S[s].get("complete")})
    fig.suptitle("Polyglot leaderboard: one benchmark, three slices" + (
        ", scored on cases that survive every language condition" if robust else ", strict all-pass per call"),
        x=0.01, ha="left",
                 fontsize=21, fontweight="bold", y=1 - 0.12/H)
    fig.text(0.07, y_mid - (gap-0.4)/H, "Per-call all-pass by condition (95% Wilson CI), pooled over slices", fontsize=16,
             fontweight="bold", va="bottom")
    sl_txt = "; ".join(slice_label(L, sl, False) for sl in L["slices"])
    fig.text(0.01, 1 - 0.62/H, f"trial 1, clean audio  ·  slices: {sl_txt}  ·  ranked = complete coverage only",
             fontsize=13.5, color="#444444")
    h0, l0 = ax.get_legend_handles_labels()
    h0 = [Line2D([], [], marker="|", ms=16, mew=3, color="#111111", ls="none") for _ in h0]
    if tc or h0:
        fig.legend(h0 + (h if tc else []), l0 + (lab if tc else []), loc="upper left",
                   bbox_to_anchor=(0.06, 0.78/H), frameon=False, fontsize=13.5, ncol=2)
    footer(fig, f"n = {'/'.join(map(str, ns))} calls per point (complete systems) (k/n under each axis); text "
           f"control n excludes the revenue slice. Source: {rel(LEADERBOARD)}.", y=0.3/H)
    save(fig, "leaderboard", rel(LEADERBOARD),
         "Unified leaderboard: Polyglot score (strict all-pass over exact-value, semantic and revenue-CRM calls) per "
         "voice system with Wilson 95% CIs, partial-coverage systems hatched and unranked, the text control as a "
         "hollow diamond; below, per-condition all-pass per system with the text control as dashed diamonds.")


def fig_slices():
    L = load_leaderboard()
    if not L:
        return
    S, voice, text, slices = L["systems"], L["voice"], L["text"], L["slices"]
    robust = any(lb_primary(S[s])[3] for s in voice + text)
    cols = slices + ["__all__"] + (["__robust__"] if robust else [])
    DATA["slices"] = {"source": rel(LEADERBOARD), "cells": {}}

    def kn(s, c):
        if c == "__all__":
            return S[s]["all_pass"], S[s]["n"]
        if c == "__robust__":
            return lb_primary(S[s])[:2]
        d = S[s]["slices"].get(c, {"k": 0, "n": 0})
        return d["k"], d["n"]

    for s in voice + text:
        DATA["slices"]["cells"][s] = {c.strip("_").replace("all", "all_slices_per_call").replace(
                                          "robust", "polyglot_score_robust_cases"): dict(zip(("k", "n"), kn(s, c)),
                                      rate=(kn(s, c)[0]/kn(s, c)[1] if kn(s, c)[1] else None),
                                      ci95=[round(x, 4) for x in wilson(*kn(s, c))] if kn(s, c)[1] else None)
                                      for c in cols}
    nv, nt = len(voice), len(text)
    fig = plt.figure(figsize=(15 + 2.6*robust, 1.15*nv + (1.15*nt+0.5 if nt else 0) + 3.2))
    gs = fig.add_gridspec(3 if nt else 1, 1, height_ratios=[nv, 0.4, nt] if nt else [1], hspace=0.0,
                          left=0.30, right=0.98, top=0.80, bottom=0.13)
    cmap = PASS_CMAP.copy()
    cmap.set_bad("#f0f0f0")

    def draw(ax, syss, text_row=False):
        mat = [[(lambda a: a[0]/a[1] if a[1] else float("nan"))(kn(s, c)) for c in cols] for s in syss]
        im = ax.imshow(mat, cmap=ListedColormap(["#f4f4f4"]) if text_row else cmap, vmin=0, vmax=1, aspect="auto")
        for i, s in enumerate(syss):
            for j, c in enumerate(cols):
                k, n = kn(s, c)
                rate = k/n if n else None
                colr = "#333333" if text_row or rate is None or rate < 0.55 else "white"
                if not n:
                    ax.text(j, i, "not run" if not text_row else "n/a (text)", ha="center", va="center",
                            fontsize=14, color="#777777", style="italic")
                    continue
                ax.text(j, i-0.14, f"{100*rate:.0f}%", ha="center", va="center", fontsize=18,
                        fontweight="bold", color=colr)
                ax.text(j, i+0.25, f"{k}/{n}", ha="center", va="center", fontsize=14, color=colr)
        ax.set_yticks(range(len(syss)))
        ax.set_yticklabels([lb_label(s, S[s]) for s in syss], fontsize=14)
        ax.set_xticks([])
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.set_xticks([x-0.5 for x in range(1, len(cols))], minor=True)
        ax.set_yticks([y-0.5 for y in range(1, len(syss))], minor=True)
        ax.grid(which="minor", color="white", linewidth=3)
        ax.tick_params(which="both", length=0)
        ax.axvline(len(slices)-0.5, color="#333333", lw=2.5)
        return im

    ax = fig.add_subplot(gs[0])
    im = draw(ax, voice)
    for lab, s in zip(ax.get_yticklabels(), voice):
        if not S[s].get("complete"):
            lab.set_style("italic")
            lab.set_color("#555555")
    ax.xaxis.tick_top()
    ax.set_xticks(range(len(cols)))
    ax.set_xticklabels([{"__all__": "All slices\n(per call)" if robust else "Polyglot score\n(all slices)",
                         "__robust__": "Polyglot score\n(robust cases)"}.get(c) or slice_label(L, c) for c in cols],
                       fontsize=14)
    ax.get_xticklabels()[-1].set_fontweight("bold")
    ax.tick_params(axis="x", which="major", length=0, pad=6)
    if nt:
        axt = fig.add_subplot(gs[2])
        draw(axt, text, text_row=True)
        for lab in axt.get_yticklabels():
            lab.set_style("italic")
        axt.add_patch(Rectangle((-0.5, -0.5), len(cols), nt, fill=False, ls=(0, (5, 3)), lw=2, ec="#555555",
                                clip_on=False))
    cax = fig.add_axes([0.30, 0.05, 0.68, 0.022])
    cb = fig.colorbar(im, cax=cax, orientation="horizontal")
    cb.set_label("voice: strict all-pass rate (grey = not run / not applicable)", fontsize=14)
    cb.set_ticks([0, .25, .5, .75, 1])
    cb.set_ticklabels(["0%", "25%", "50%", "75%", "100%"])
    cb.outline.set_visible(False)
    fig.suptitle("All-pass by slice: system × slice", x=0.01, y=0.985, ha="left", fontsize=20, fontweight="bold")
    fig.text(0.01, 0.92, f"{rel(LEADERBOARD)}  ·  trial 1, clean audio  ·  k/n = calls passing strictly / calls "
             "scored" + ("; last column = cases passing in all four conditions" if robust else "")
             + "  ·  dashed row = text-input control", fontsize=13.5, color="#444444")
    save(fig, "slices", rel(LEADERBOARD),
         "Strict all-pass per system and slice (exact-value, semantic, revenue CRM state) plus the pooled Polyglot "
         "score; dashed row = text control (no revenue slice).")


# ---------------------------------------------------------------------------
# Figure 6: example cards (PNG + HTML)
# ---------------------------------------------------------------------------
AR = re.compile(r"[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]")


def base_dir(text):
    for ch in text:
        if AR.match(ch):
            return "R"
        if ch.isalpha():
            return "L"
    return "L"


DIGIT_RUN = re.compile(r"\d[\d ,.]*\d")
ISOLATES = re.compile("[\u2066-\u2069]")


def shape(line, base="L"):
    """Arabic letter shaping + bidi reordering for matplotlib (which has neither).
    In RTL paragraphs, digit runs such as '3 1 8 4 4 7 9' are isolated LTR so they read in
    spoken order."""
    if not AR.search(line) or arabic_reshaper is None:
        return line
    if base == "R":
        line = DIGIT_RUN.sub(lambda m: "\u2066"+m.group(0)+"\u2069", line)
    return ISOLATES.sub("", get_display(arabic_reshaper.reshape(line), base_dir=base))


def split_switch(english, text, variant, override=None):
    """(plain prefix, highlighted switched part, english gloss of the switched part)."""
    if override and override in text:
        i = text.index(override)
        return text[:i].rstrip(), override, None
    if variant in ("mixed", "native"):
        return "", text, english
    if variant == "intra":
        a, b = english.split(), text.split()
        n = 0
        while n < min(len(a), len(b)) and a[n] == b[n]:
            n += 1
        return " ".join(b[:n]), " ".join(b[n:]), " ".join(a[n:])
    return text, "", None


def build_cards(rep):
    rows = rep["rows"]
    lookup = {(r["system"], r["case_id"], r["variant"], r["trial"]): r for r in rows}
    systems = {r["system"] for r in rows}
    idx = None

    def from_score(system, case, variant):
        """Row built from the per-call score.json when the main results file lacks this dataset."""
        nonlocal idx
        idx = idx or dataset_index()
        info = idx.get(case)
        sc = load_json(info["runs"]/system/"calls"/case/variant/"score.json") if info else None
        if not sc:
            return None
        return {**sc, "system": system, "trial": 1, "_info": info, "_excluded": False, "_from_score": True,
                "_source": "score.json", "switch_transcript": (sc.get("user_transcripts") or {}).get("1")}

    cards = []
    for spec in CARDS + V4_CARDS:
        r = lookup.get((spec["system"], spec["case"], spec["variant"], 1))
        if r is None and spec in V4_CARDS:
            r = from_score(spec["system"], spec["case"], spec["variant"])
            if r:
                systems = systems | {s_ for s_ in (d_.name for d_ in r["_info"]["runs"].iterdir()) if is_text(s_)}
        if not r or r["status"] != "ok" or not r["_info"]:
            warn(f"card {spec['case']}/{spec['variant']} {spec['system']}: not in results; skipped")
            continue
        f = spec["field"]
        d = call_dir(r)
        score = load_json(d/"score.json") if d else None
        subs = load_json(d/"submissions.json") if d else None
        raw_rec = parse_record(subs[0]) if subs and len(subs) == 1 else None
        ok = (r.get("target_pass") is False
              and (r.get("prediction") or {}).get(f) == spec["submitted"]
              and score and score["prediction"].get(f) == spec["submitted"] and score["target_pass"] is False
              and raw_rec and raw_rec.get(f) == spec["submitted"])
        if not ok:
            warn(f"card {spec['case']}/{spec['variant']} {spec['system']}: raw JSON does not show "
                 f"{f}={spec['submitted']!r}; skipped")
            continue
        case = r["_info"]["case"]
        crit = (case["native"]["switch"] if spec["variant"] == "native" else case["switch"][spec["variant"]])
        pre, hi, gloss = split_switch(case["switch"]["english"], crit, spec["variant"], spec.get("highlight"))
        dom = (r["_info"]["data"].get("domains") or {}).get(r["domain"], {})
        tc = text_control_for(spec["system"], systems)
        tr = lookup.get((tc, spec["case"], spec["variant"], 1)) if tc else None
        if tc and tr is None and r.get("_from_score"):
            tr = from_score(tc, spec["case"], spec["variant"])
        if spec.get("require_text_control_pass") and not (tr and tr.get("target_pass")):
            warn(f"card {spec['case']}/{spec['variant']} {spec['system']}: text control does not pass; skipped")
            continue
        cat = classify(r, f)
        cards.append({
            **spec, "kind": kind(spec["system"], rows), "language_pair": r["language_pair"],
            "dialect": r.get("dialect"), "dataset": r["_info"]["version"],
            "task": f"Deal-desk handoff. Target field {f}: {(dom.get('fields') or {}).get(f, '')}. "
                    "Later corrections replace earlier values.",
            "input_prefix": pre, "input_switch": hi, "gloss": gloss, "turn_base": base_dir(crit),
            "heard": (score.get("user_transcripts") or {}).get("1", ""),
            "replied": (score.get("agent_text") or {}).get("1", ""),
            "expected": score["expected"][f], "category": TAX_LABEL[cat[0]],
            "text_control": tc and pretty(tc),
            "text_control_value": tr and (tr.get("prediction") or {}).get(f),
            "text_control_pass": tr and bool(tr.get("target_pass")),
            "source": rel(d),
            "notes": ([f"also wrong in the same call: " + "; ".join(
                f"{g} = {_fmt(r['prediction'].get(g))} (expected {_fmt(score['expected'].get(g))})"
                for g in r.get("target_fields") or [] if g != f and (r.get("checks") or {}).get(g) != "correct")]
                if spec.get("list_other_fails") and any(g != f and (r.get("checks") or {}).get(g) != "correct"
                                                        for g in r.get("target_fields") or []) else [])
            + (["v4 run in progress: row read from the per-call score.json (not yet in the combined results file)"]
               if r.get("_from_score") else [])})
    cards += build_revenue_cards()
    return cards


def _state_str(opp):
    return ", ".join(f"{k}={v}" for k, v in opp.items() if k != "company")


def build_revenue_cards():
    data = load_json(REVENUE) or {}
    rows = {(r["system"], r["case_id"], r["variant"]): r for r in data.get("rows", [])}
    hard = load_json(BENCH/"hard"/"cases.json") or {}
    cases = {c["id"]: c for c in hard.get("cases", [])}
    out = []
    for spec in REVENUE_CARDS:
        tag = f"revenue card {spec['case']}/{spec['variant']} {spec['system']}"
        d = REVENUE_RUNS/spec["system"]/spec["case"]/spec["variant"]
        res = load_json(d/"result.json")
        row = rows.get((spec["system"], spec["case"], spec["variant"]))
        opp, fld, val = spec["touched"]
        if not res or not row or spec["case"] not in cases:
            warn(f"{tag}: result.json or results row missing; skipped")
            continue
        calls = [t for t in res.get("trace", []) if (t.get("arguments") or {}).get("opportunity_id") == opp]
        ok = (res.get("status") == "ok" and res.get("all_pass") is False and row.get("all_pass") is False
              and res.get("final_state") == row.get("final_state") and res.get("trace") == row.get("trace")
              and (res.get("checks") or {}).get(spec["check"]) is True
              and res["final_state"]["opportunities"][opp].get(fld) == val
              and res["expected_state"]["opportunities"][opp].get(fld) != val
              and any((t.get("arguments") or {}).get(fld) == val for t in calls))
        if not ok:
            warn(f"{tag}: raw result.json does not show {opp}.{fld}={val!r} written; skipped")
            continue
        case = cases[spec["case"]]
        crit = case["native"]["switch"] if spec["variant"] == "native" else case["switch"][spec["variant"]]
        pre, hi, gloss = split_switch(case["switch"]["english"], crit, spec["variant"], spec.get("highlight"))
        exp, fin = res["expected_state"]["opportunities"], res["final_state"]["opportunities"]
        mine = [o for o in exp if exp[o].get("company") == res["expected"].get("company")]
        own = mine[0] if mine else "OPP-101"
        wrong = [t for t in calls if (t.get("arguments") or {}).get(fld) == val][0]
        args = ", ".join(f"{k}={v}" for k, v in wrong["arguments"].items() if k != "opportunity_id" and v is not None)
        out.append({
            **spec, "type": "revenue", "kind": kind(spec["system"]), "language_pair": case["language_pair"],
            "dialect": case.get("dialect"), "dataset": f"{hard.get('version', 'polyglot-hard')} revenue CRM slice",
            "task": f"Revenue CRM sandbox: update the caller's opportunity ({res['expected'].get('company')}, {own}) "
                    f"with tool calls and leave every other record untouched. Distractor {opp} = "
                    f"{exp[opp].get('company')}.",
            "input_prefix": pre, "input_switch": hi, "gloss": gloss, "turn_base": base_dir(crit),
            "heard": (res.get("user_transcripts") or {}).get("1", ""),
            "replied": (res.get("agent_text") or {}).get("1", ""),
            "field": f"{opp}.{fld}", "submitted": val,
            "bad_lines": [f"turn {wrong['turn']}: update_opportunity({opp}, {args})",
                          f"final {opp} ({fin[opp].get('company')}): {fld}={fin[opp].get(fld)}"],
            "good_lines": [f"{opp} untouched ({fld}={exp[opp].get(fld)})",
                           f"{own}: {_state_str(exp[own])}"],
            "expected": exp[opp].get(fld),
            "category": "wrong record touched (distractor written)",
            "notes": ["failed checks: " + ", ".join(res.get("failures", [])) + "; the same call passes for "
                      + (", ".join(pretty(s_) for s_ in sorted({r_["system"] for r_ in data.get("rows", [])
                                                                if r_["case_id"] == spec["case"]
                                                                and r_["variant"] == spec["variant"]
                                                                and r_.get("all_pass")})) or "no system")],
            "text_control": None, "text_control_value": None, "text_control_pass": None,
            "source": rel(d/"result.json")})
    return out


def _fmt(v):
    return "null" if v is None else str(v)


def card_lines(c, wrap):
    """List of (kind, text) display rows for one card, before shaping."""
    def W(t, w=wrap):
        return textwrap.wrap(t, w) or [""]
    out = [("label", "TASK")] + [("body", x) for x in W(c["task"])]
    out.append(("gap", ""))
    cond = {"english": "English only", "mixed": f"critical turn fully in {c['language_pair'].split('-')[0]}",
            "intra": "code-switch inside the critical turn",
            "native": f"all turns in {c['language_pair'].split('-')[0]}"}[c["variant"]]
    out.append(("label", f"INPUT  ·  caller, critical turn ({cond}{', ' + c['dialect'] if c['dialect'] not in (None, 'standard') else ''})"))
    if c["input_prefix"]:
        out += [("body", x) for x in W(c["input_prefix"])]
    if c["input_switch"]:
        for x in W(c["input_switch"], wrap-2):
            pure = AR.search(x) and not re.search(r"[A-Za-z]", x)
            out.append(("hi", x, "R" if pure else c["turn_base"]))
    if c["gloss"]:
        out += [("gloss", x) for x in W("≈ “" + c["gloss"] + "”")]
    out.append(("gap", ""))
    out.append(("label", "OUTPUT  ·  " + pretty(c["system"])))
    out.append(("sublabel", "Transcript of the caller turn (system's own ASR / input transcription):"))
    out += [("body", x, base_dir(c["heard"])) for x in W(c["heard"])]
    out += [("body", x) for x in W("Agent: “" + c["replied"] + "”")]
    if c.get("bad_lines"):
        out.append(("sublabel", "CRM tool call and final state:"))
        out += [("badsm", x) for b in c["bad_lines"] for x in W(b, int(wrap*0.8))]
    else:
        out.append(("bad", f"Submitted {c['field']} = {_fmt(c['submitted'])}"))
    out.append(("gap", ""))
    out.append(("label", "EXPECTED"))
    if c.get("good_lines"):
        out += [("goodsm", x) for g in c["good_lines"] for x in W(g, int(wrap*0.8))]
    else:
        out.append(("good", f"{c['field']} = {_fmt(c['expected'])}"))
    out.append(("gap", ""))
    res = f"FAIL  ·  {c['category']}"
    out.append(("result", res))
    if c["text_control"]:
        tcv = f"{c['text_control']} on the same words as text: {_fmt(c['text_control_value'])} " \
              f"({'pass' if c['text_control_pass'] else 'also fails'})"
        out += [("small", x) for x in W(tcv, int(wrap*1.1))]
    for n_ in c.get("notes") or []:
        out += [("small", x) for x in W(n_, int(wrap*1.1))]
    return out


STYLE = {"label": dict(fontsize=12.5, fontweight="bold", color="#555555"),
         "body": dict(fontsize=14.5, color="#111111"),
         "sublabel": dict(fontsize=12.5, color="#555555"),
         "hi": dict(fontsize=14.5, color="#111111", fontweight="bold"),
         "gloss": dict(fontsize=13.5, color="#555555", style="italic"),
         "bad": dict(fontsize=16, color=OI["vermillion"], fontweight="bold", family="DejaVu Sans Mono"),
         "good": dict(fontsize=16, color=OI["green"], fontweight="bold", family="DejaVu Sans Mono"),
         "badsm": dict(fontsize=13.5, color=OI["vermillion"], fontweight="bold", family="DejaVu Sans Mono"),
         "goodsm": dict(fontsize=13.5, color=OI["green"], fontweight="bold", family="DejaVu Sans Mono"),
         "result": dict(fontsize=16, color=OI["vermillion"], fontweight="bold"),
         "small": dict(fontsize=12.5, color="#444444"),
         "gap": dict(fontsize=7)}
LH = 1.42  # line height in em


def card_height(lines, width):
    pts = sum(STYLE[ln[0]]["fontsize"]*LH for ln in lines) + 18*LH*2 + 30
    return pts/72


def draw_card(ax, c, lines, w_in, h_in):
    ax.set_xlim(0, w_in*72)
    ax.set_ylim(h_in*72, 0)
    ax.axis("off")
    W, H = w_in*72, h_in*72
    ax.add_patch(FancyBboxPatch((4, 4), W-8, H-8, boxstyle="round,pad=0,rounding_size=10",
                                fc="white", ec="#cccccc", lw=1.5))
    ax.add_patch(Rectangle((4, 4), 9, H-8, fc=OI["vermillion"], ec="none"))
    x0, y = 26, 14
    ax.text(x0, y, c["headline"], fontsize=17, fontweight="bold", va="top", ha="left")
    y += 17*LH + 2
    ax.text(x0, y, f"{pretty(c['system'])}, {c['kind'].split(' (')[0]}  ·  {c['case']}  ·  {c['variant']}  ·  "
            f"{c['dataset']}",
            fontsize=12.5, color="#555555", va="top")
    y += 13*LH + 8
    for k, t, *b in lines:
        st = STYLE[k]
        if k == "gap":
            y += st["fontsize"]*LH
            continue
        base = b[0] if b else base_dir(t)
        disp = shape(t, base)
        kw = dict(st)
        if k == "hi":
            ax.add_patch(Rectangle((x0-4, y-2), W-x0-18, st["fontsize"]*LH, fc="#F7EE8F", ec="none"))
            ha, xx = ("right", W-22) if base == "R" else ("left", x0)
        else:
            ha, xx = ("right", W-22) if base == "R" else ("left", x0)
        ax.text(xx, y, disp, va="top", ha=ha, **kw)
        y += st["fontsize"]*LH


def fig_cards(rep):
    cards = build_cards(rep)
    if not cards:
        return
    DATA["example_cards"] = [{k: c[k] for k in ("system", "case", "variant", "field", "submitted", "expected",
                                                 "heard", "category", "text_control_value", "source")}
                             for c in cards]
    w_in, wrap = 10.0, 100
    all_lines = [card_lines(c, wrap) for c in cards]
    hs = [card_height(lines, w_in) + 0.55 for lines in all_lines]
    for i, (c, lines, h) in enumerate(zip(cards, all_lines, hs), 1):
        fig = plt.figure(figsize=(w_in, h))
        ax = fig.add_axes([0, 0, 1, 1])
        draw_card(ax, c, lines, w_in, h)
        fig.savefig(OUT/f"example_card_{i}.png", dpi=200, bbox_inches=None, metadata={"Software": None})
        fig.savefig(OUT/f"example_card_{i}.svg", bbox_inches=None, metadata={"Date": None})
        plt.close(fig)
    ncol = 2 if len(cards) > 1 else 1
    nrow = math.ceil(len(cards)/ncol)
    row_h = [max(hs[r*ncol:(r+1)*ncol]) for r in range(nrow)]
    gap, top = 0.25, 0.9
    H = sum(row_h) + gap*(nrow-1) + top
    Wt = w_in*ncol + gap*(ncol-1)
    fig = plt.figure(figsize=(Wt, H))
    fig.text(0.1/Wt, 1-0.15/H, "Real failures from the raw call JSON", fontsize=20, fontweight="bold", va="top")
    srcs = rep["name"] + (" + revenue CRM slice" if any(c.get("type") == "revenue" for c in cards) else "")
    fig.text(0.1/Wt, 1-0.55/H, f"{srcs}  ·  trial 1  ·  each card = one call (n = 1); "
             "highlight = the switched (or corrected) span", fontsize=13.5, color="#444444", va="top")
    ytop = H - top
    for i, (c, lines) in enumerate(zip(cards, all_lines)):
        r, col = divmod(i, ncol)
        y1 = ytop - sum(row_h[:r]) - gap*r
        ax = fig.add_axes([(col*(w_in+gap))/Wt, (y1-row_h[r])/H, w_in/Wt, row_h[r]/H])
        draw_card(ax, c, lines, w_in, row_h[r])
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT/"example_cards.png", dpi=200, bbox_inches=None, metadata={"Software": None})
    fig.savefig(OUT/"example_cards.svg", bbox_inches=None, metadata={"Date": None})
    plt.close(fig)
    MADE.append(("example_cards", "per-call score.json + submissions.json (paths in cards.html)",
                 f"{len(cards)} verified real failures (incl. {sum(c.get('type') == 'revenue' for c in cards)} "
                 "revenue-CRM) in Task / Input / Output / Expected / Result form; "
                 f"also example_card_1..{len(cards)}.png and cards.html."))
    print("wrote", rel(OUT/"example_cards.png"), f"+ {len(cards)} single cards")
    write_cards_html(cards, rep)


def write_cards_html(cards, rep):
    e = html.escape
    css = """<style>
.pg-cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(420px,1fr));gap:16px;font-family:Arial,'Noto Sans Arabic',sans-serif;font-size:16px;line-height:1.45;color:#111}
.pg-card{border:1px solid #ccc;border-left:8px solid #D55E00;border-radius:10px;padding:14px 18px;background:#fff}
.pg-card h3{margin:0 0 2px;font-size:19px}.pg-card .meta{color:#555;font-size:13px;margin-bottom:8px}
.pg-card .lab{font-size:12px;font-weight:bold;letter-spacing:.06em;color:#555;margin-top:10px}
.pg-card mark{background:#F7EE8F;font-weight:bold;padding:0 2px}.pg-card .gloss{color:#555;font-style:italic;font-size:14px}
.pg-card .bad{color:#D55E00;font-weight:bold;font-family:'DejaVu Sans Mono',Menlo,monospace;font-size:17px}
.pg-card .good{color:#009E73;font-weight:bold;font-family:'DejaVu Sans Mono',Menlo,monospace;font-size:17px}
.pg-card .res{color:#D55E00;font-weight:bold;font-size:17px;margin-top:10px}.pg-card .small{color:#444;font-size:13px}
</style>"""
    parts = [f"<!-- generated by benchmark/make_figures.py from {e(rel(rep['dir']))} + per-call JSON; do not edit -->",
             css, '<div class="pg-cards">']
    for c in cards:
        parts.append('<div class="pg-card">')
        parts.append(f"<h3>{e(c['headline'])}</h3>")
        parts.append(f'<div class="meta">{e(pretty(c["system"]))} ({e(c["kind"])}) · {e(c["case"])} · '
                     f'{e(c["variant"])} · {e(c["dataset"])}</div>')
        parts.append(f'<div class="lab">TASK</div><div>{e(c["task"])}</div>')
        parts.append('<div class="lab">INPUT · caller, critical turn</div><div dir="auto">'
                     + e(c["input_prefix"]) + (" " if c["input_prefix"] else "")
                     + (f'<mark dir="auto">{e(c["input_switch"])}</mark>' if c["input_switch"] else "") + "</div>")
        if c["gloss"]:
            parts.append(f'<div class="gloss">≈ “{e(c["gloss"])}”</div>')
        parts.append(f'<div class="lab">OUTPUT · {e(pretty(c["system"]))}</div>'
                     f'<div class="small">Transcript of the caller turn (system\'s own ASR / input transcription):</div>'
                     f'<div dir="auto">{e(c["heard"])}</div>'
                     f'<div>Agent: “{e(c["replied"])}”</div>'
                     + ("".join(f'<div class="bad" style="font-size:14px">{e(b)}</div>' for b in c["bad_lines"])
                        if c.get("bad_lines") else
                        f'<div class="bad">Submitted {e(c["field"])} = {e(_fmt(c["submitted"]))}</div>'))
        parts.append('<div class="lab">EXPECTED</div>'
                     + ("".join(f'<div class="good" style="font-size:14px">{e(g)}</div>' for g in c["good_lines"])
                        if c.get("good_lines") else
                        f'<div class="good">{e(c["field"])} = {e(_fmt(c["expected"]))}</div>'))
        parts.append(f'<div class="res">Result: FAIL · {e(c["category"])}</div>')
        if c["text_control"]:
            parts.append(f'<div class="small">{e(c["text_control"])} on the same words as text: '
                         f'{e(_fmt(c["text_control_value"]))} ({"pass" if c["text_control_pass"] else "also fails"})</div>')
        for n_ in c.get("notes") or []:
            parts.append(f'<div class="small">{e(n_)}</div>')
        parts.append(f'<div class="small">source: <code>{e(c["source"])}</code></div></div>')
    parts.append("</div>")
    (OUT/"cards.html").write_text("\n".join(parts)+"\n", encoding="utf-8")
    print("wrote", rel(OUT/"cards.html"))


# ---------------------------------------------------------------------------
def write_readme(v3, v2):
    lines = ["# Polyglot figures", "",
             "Generated by `benchmark/make_figures.py` (read-only over result files; no model calls). "
             "Regenerate with:", "", "```", "../.polyglot-venv/bin/python benchmark/make_figures.py", "```", "",
             f"Main dataset: **{v3['name']}** from `{rel(v3['dir']/'results.json')}` "
             "(the script prefers `benchmark/exact_results/` when present, else `benchmark/hard_v3_results/`). "
             "Main figures use headline numbers: trial 1, complete english/mixed/intra/native quadruples, "
             + (f"excluding `{'/'.join(v3['exclude'])}` cases ({v3['n_excluded_cases']}) per the dataset's "
                "`analysis.json`." if v3["exclude"] else "no exclusions."), "",
             "Each figure has a `.png` (200 dpi) and `.svg`. Every plotted number is in `figures_data.json`.", "",
             "| Figure | Data source | Caption |", "|---|---|---|"]
    for name, src, cap in MADE:
        lines.append(f"| `{name}.png` | `{src}` | {cap} |")
    lines += ["", "Other outputs: `failure_taxonomy.csv` (one row per failed target field, all trials, with "
              "`headline` flag), `cards.html` (HTML snippet of the example cards), `figures_data.json`.", "",
              "## Failure-taxonomy rules (applied in order, first match wins)", ""]
    for i, (k, lab, rule) in enumerate(TAXONOMY_RULES, 1):
        lines.append(f"{i}. **{lab}** (`{k}`): {rule}")
    lines += ["", "A target field whose value is right but whose call was zeroed by the scorer's submission "
              "protocol gate is also listed (as protocol_failure).", "",
              "## Notes", "",
              "- *Attribution* joins every failed voice cell with the text-control run on the same case × "
              "condition. The text control is one text model given the gold caller text, so for systems other "
              "than its own model 'reasoning' means 'also hard for a text model'.",
              "- Wilson intervals with n ≈ 10 per cell are wide; treat condition contrasts as descriptive.",
              "- `pass_k.png` appears only once repeated trials (`<system>/trial-N/`) are in the results file.",
              "- Systems are auto-discovered; a system with no complete quadruple (e.g. a run still in progress) "
              "is omitted from the headline figures."]
    if WARNINGS:
        lines += ["", "## Warnings from the last run", ""] + [f"- {w}" for w in sorted(set(WARNINGS))]
    (OUT/"README.md").write_text("\n".join(lines)+"\n", encoding="utf-8")
    print("wrote", rel(OUT/"README.md"))


# ---------------------------------------------------------------------------
# README figures (paper / FT style): leaderboard, condition_profile, heatmap_target_pass.
# All three read benchmark/leaderboard/results.json only.
# ---------------------------------------------------------------------------
INK, MUTED, RULE, GRIDC = "#222222", "#6b6b6b", "#bdbdbd", "#e6e6e6"
PAPER_COLORS = {"gemini-live-gemini-3.1-flash-live-preview": "#1f4e79",   # deep blue
                "gemini-live-gemini-4-live": "#5b9bbd",                   # light blue
                "gemini-live-gemini-3.8-live": "#3d3d3d",                 # dark grey
                "deepgram-agent-gpt-4.1-mini": "#c0622b"}                 # burnt orange
PAPER_NAMES = {"gemini-live-gemini-3.1-flash-live-preview": "Gemini 3.1 Flash Live",
               "gemini-live-gemini-4-live": "Gemini 4 Live", "gemini-live-gemini-3.8-live": "Gemini 3.8 Live",
               "deepgram-agent-gpt-4.1-mini": "Deepgram Voice Agent"}
PAPER_COND = {"english": "English", "mixed": "Full switch", "intra": "Mid-sentence", "native": "Native"}
PAPER_RC = {"font.family": ["Arial", "Helvetica", "DejaVu Sans"], "font.size": 14,
            "axes.edgecolor": RULE, "axes.linewidth": 0.8, "xtick.color": MUTED, "ytick.color": INK,
            "xtick.labelsize": 13, "ytick.labelsize": 14, "xtick.major.size": 0, "ytick.major.size": 0,
            "axes.spines.left": False, "axes.spines.top": False, "axes.spines.right": False}


def paper_name(s):
    if is_text(s):
        return "Text control"
    return PAPER_NAMES.get(s, pretty(s))


def paper_color(s, voice):
    return PAPER_COLORS.get(s) or system_color(s, voice)


def paper_head(fig, title, sub):
    fig.text(0.02, 0.975, title, ha="left", va="top", fontsize=19, fontweight="bold", color=INK)
    fig.text(0.02, 0.905, sub, ha="left", va="top", fontsize=13, color=MUTED)


def paper_save(fig, name, caption):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT/f"{name}.png", dpi=220, metadata={"Software": None}, bbox_inches=None)
    fig.savefig(OUT/f"{name}.svg", metadata={"Date": None}, bbox_inches=None)
    plt.close(fig)
    MADE.append((name, rel(LEADERBOARD), caption))
    print("wrote", rel(OUT/f"{name}.png"), "+ .svg")


def paper_order(L):
    S = L["systems"]
    voice = sorted(L["voice"], key=lambda s: -lb_primary(S[s])[0]/max(lb_primary(S[s])[1], 1))
    return voice, L["text"]


def fig_leaderboard_paper():
    L = load_leaderboard()
    if not L:
        return
    S = L["systems"]
    voice, text = paper_order(L)
    with plt.rc_context(PAPER_RC):
        fig = plt.figure(figsize=(11, 5.6))
        ax = fig.add_axes([0.25, 0.12, 0.70, 0.66])
        rows, y = [], 0.0
        for s in voice:
            rows.append((s, y))
            y += 1
        div = y - 0.5 + 0.35
        y += 0.7
        for s in text:
            rows.append((s, y))
            y += 1
        DATA["leaderboard"] = {"source": rel(LEADERBOARD), "ci": "Wilson 95%",
                               "metric": "share of cases passed strictly in all four language conditions",
                               "systems": {}}
        for s, yy in rows:
            k, n, _, _ = lb_primary(S[s])
            p = k/n
            lo, hi = wilson(k, n)
            if is_text(s):
                ax.barh(yy, p, height=0.6, facecolor="white", edgecolor=MUTED, lw=1.4, zorder=2)
            else:
                ax.barh(yy, p, height=0.6, color=paper_color(s, voice), lw=0, zorder=2)
            ax.plot([lo, hi], [yy, yy], color="black", lw=1.1, zorder=3, solid_capstyle="butt")
            for xv in (lo, hi):
                ax.plot([xv, xv], [yy-0.09, yy+0.09], color="black", lw=1.1, zorder=3)
            ax.text(hi + 0.015, yy, f"{p*100:.1f}%", va="center", ha="left", fontsize=14,
                    color=MUTED if is_text(s) else INK, fontweight="normal" if is_text(s) else "bold")
            DATA["leaderboard"]["systems"][s] = {"k": k, "n": n, "rate": p, "ci95": [round(lo, 4), round(hi, 4)]}
        if text:
            ax.axhline(div, color=RULE, lw=0.8, xmin=-0.30, xmax=1.0, clip_on=False)
            ax.text(0.0, div + 0.12, "text control (not voice)", transform=ax.get_yaxis_transform(),
                    ha="left", va="top", fontsize=12, color=MUTED, style="italic")
        ax.set_yticks([yy for _, yy in rows])
        ax.set_yticklabels([paper_name(s) if not is_text(s) else "Gemini 3.8 Live, text input" for s, _ in rows])
        for lab, (s, _) in zip(ax.get_yticklabels(), rows):
            if is_text(s):
                lab.set_color(MUTED)
        ax.set_ylim(y - 0.4, -0.6)
        ax.set_xlim(0, 1)
        ax.set_xticks([0, .25, .5, .75, 1])
        ax.set_xticklabels(["0%", "25%", "50%", "75%", "100%"])
        ax.spines["bottom"].set_visible(False)
        ax.tick_params(axis="x", pad=2)
        nv = sorted({lb_primary(S[s])[1] for s in voice})
        nt = sorted({lb_primary(S[s])[1] for s in text})
        paper_head(fig, "Polyglot score by system",
                   f"Cases passed in all four language conditions, with 95% Wilson CI. "
                   f"n = {'/'.join(map(str, nv))} cases (text control {'/'.join(map(str, nt))}). "
                   f"Source: {rel(LEADERBOARD)}")
        paper_save(fig, "leaderboard",
                   "Polyglot score (share of cases passing strictly in all four language conditions) per voice "
                   "system with 95% Wilson CIs; the hollow bar is the text-input control, not a voice system.")


def _spread(vals, gap):
    """Nudge label y-positions apart so none are closer than `gap` (keeps order)."""
    idx = sorted(range(len(vals)), key=lambda i: vals[i])
    out = list(vals)
    for _ in range(50):
        moved = False
        for a, b in zip(idx, idx[1:]):
            d = out[b] - out[a]
            if d < gap:
                shift = (gap - d)/2
                out[a] -= shift
                out[b] += shift
                moved = True
        if not moved:
            break
    return out


def fig_condition_profile_paper():
    L = load_leaderboard()
    if not L:
        return
    S = L["systems"]
    voice, text = paper_order(L)
    x = list(range(4))
    with plt.rc_context(PAPER_RC):
        fig = plt.figure(figsize=(11, 6.2))
        ax = fig.add_axes([0.08, 0.10, 0.66, 0.70])
        ends, DATA["condition_profile"] = [], {"source": rel(LEADERBOARD), "systems": {}}
        for s in text + voice:
            kn = [(S[s]["variants"][v]["k"], S[s]["variants"][v]["n"]) for v in VARIANTS]
            p = [k/n for k, n in kn]
            if is_text(s):
                ax.plot(x, p, color="#9a9a9a", lw=1.8, ls=(0, (4, 3)), marker="o", ms=6, mfc="white",
                        mec="#9a9a9a", mew=1.4, zorder=2)
                ends.append((p[-1], "Text control (not voice)", "#8a8a8a"))
            else:
                c = paper_color(s, voice)
                ax.plot(x, p, color=c, lw=2.4, marker="o", ms=8, zorder=3)
                ends.append((p[-1], paper_name(s), c))
            DATA["condition_profile"]["systems"][s] = {v: {"k": k, "n": n} for v, (k, n) in zip(VARIANTS, kn)}
        ys = _spread([e[0] for e in ends], 0.042)
        for (yv, lab, c), yl in zip(ends, ys):
            ax.text(3.12, yl, lab, va="center", ha="left", fontsize=13.5, color=c,
                    fontweight="normal" if lab.startswith("Text") else "bold", clip_on=False)
        ax.set_xticks(x)
        ax.set_xticklabels([PAPER_COND[v] for v in VARIANTS], color=INK, fontsize=14)
        ax.set_xlim(-0.15, 3.05)
        ax.set_ylim(0.34, 1.02)
        ax.set_yticks([.4, .6, .8, 1])
        ax.set_yticklabels(["40%", "60%", "80%", "100%"], color=MUTED)
        ax.grid(axis="y", color=GRIDC, lw=0.8)
        ax.set_axisbelow(True)
        ax.spines["bottom"].set_color(RULE)
        nv = sorted({S[s]["variants"][v]["n"] for s in voice for v in VARIANTS})
        nt = sorted({S[s]["variants"][v]["n"] for s in text for v in VARIANTS})
        paper_head(fig, "Pass rate by language condition",
                   f"Calls passed strictly, per condition. n = {'/'.join(map(str, nv))} calls per point "
                   f"(text control {'/'.join(map(str, nt))}). Source: {rel(LEADERBOARD)}")
        paper_save(fig, "condition_profile",
                   "Per-call strict all-pass rate per language condition, one line per voice system; the dashed "
                   "grey line is the text-input control.")


def fig_heatmap_paper():
    L = load_leaderboard()
    if not L:
        return
    S = L["systems"]
    voice, text = paper_order(L)
    order = voice + text
    cmap = LinearSegmentedColormap.from_list("paper_blue", ["#f4f7fb", "#9ebcd9", "#1f4e79"])
    lo_v = 0.3
    with plt.rc_context(PAPER_RC):
        fig = plt.figure(figsize=(11, 5.6))
        ax = fig.add_axes([0.25, 0.06, 0.72, 0.70])
        DATA["heatmap_target_pass"] = {"source": rel(LEADERBOARD), "metric": "per-call strict all-pass",
                                       "systems": {}}
        gap = 0.25
        for i, s in enumerate(order):
            yy = i + (gap if is_text(s) else 0)
            for j, v in enumerate(VARIANTS):
                k, n = S[s]["variants"][v]["k"], S[s]["variants"][v]["n"]
                p = k/n
                t = min(max((p - lo_v)/(1 - lo_v), 0), 1)
                ax.add_patch(Rectangle((j, yy), 1, 1, facecolor=cmap(t), edgecolor="white", lw=3))
                ax.text(j + 0.5, yy + 0.5, f"{p*100:.0f}%", ha="center", va="center", fontsize=15,
                        color="white" if t > 0.55 else INK)
            DATA["heatmap_target_pass"]["systems"][s] = {v: S[s]["variants"][v] for v in VARIANTS}
        ys = [i + (gap if is_text(s) else 0) + 0.5 for i, s in enumerate(order)]
        ax.set_xlim(0, 4)
        ax.set_ylim(len(order) + gap, 0)
        ax.set_yticks(ys)
        ax.set_yticklabels([paper_name(s) if not is_text(s) else "Text control (not voice)" for s in order])
        for lab, s in zip(ax.get_yticklabels(), order):
            if is_text(s):
                lab.set_color(MUTED)
                lab.set_style("italic")
        ax.xaxis.tick_top()
        ax.set_xticks([j + 0.5 for j in range(4)])
        ax.set_xticklabels([PAPER_COND[v] for v in VARIANTS], color=INK, fontsize=14)
        ax.tick_params(axis="x", pad=6)
        for sp in ax.spines.values():
            sp.set_visible(False)
        nv = sorted({S[s]["variants"][v]["n"] for s in voice for v in VARIANTS})
        nt = sorted({S[s]["variants"][v]["n"] for s in text for v in VARIANTS})
        paper_head(fig, "Pass rate by system and condition",
                   f"Calls passed strictly. n = {'/'.join(map(str, nv))} per cell "
                   f"(text control {'/'.join(map(str, nt))}). Source: {rel(LEADERBOARD)}")
        paper_save(fig, "heatmap_target_pass",
                   "Per-call strict all-pass rate per voice system and language condition (darker = higher); "
                   "the bottom row is the text-input control, not a voice system.")


def main():
    global OUT
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--results", type=Path, help="override the main results dir")
    ap.add_argument("--out", type=Path, default=OUT, help="output dir (default demo/figures)")
    args = ap.parse_args()
    OUT = args.out
    idx = dataset_index()
    cands = [args.results] if args.results else list(V3_CANDIDATES)
    v3 = next((rep for d in cands if (d/"results.json").exists() for rep in [load_report(d, idx)] if rep), None)
    if not v3:
        print("no main results file found in", [rel(d) for d in cands], file=sys.stderr)
        return 1
    print(f"main results: {rel(v3['dir'])} ({v3['name']}, {len(v3['rows'])} rows, "
          f"systems: {', '.join(sorted({r['system'] for r in v3['rows']}))})")
    OUT.mkdir(parents=True, exist_ok=True)
    fig_leaderboard_paper()
    fig_slices()
    fig_heatmap_paper()
    fig_condition_profile_paper()
    fig_attribution(v3)
    fig_taxonomy(v3)
    fig_revenue()
    fig_cards(v3)
    fig_pass_k(v3)
    v2 = load_report(V2_DIR, idx) if (V2_DIR/"results.json").exists() else None
    if v2:
        fig_heatmap(v2, "heatmap_target_pass_v2", "Polyglot-Hard v2: target-field pass rate (supplementary)",
                    "Same heatmap on the earlier v2 dataset (categorical targets): near ceiling, which "
                    "motivated v3's exact spoken values.")
    (OUT/"figures_data.json").write_text(json.dumps(DATA, indent=1, ensure_ascii=False, sort_keys=True,
                                                    default=list)+"\n", encoding="utf-8")
    write_readme(v3, v2)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
