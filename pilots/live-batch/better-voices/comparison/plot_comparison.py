"""Plot model scores and actions from the shared Better Voices calls."""

import argparse
from pathlib import Path

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.patches import Patch, Rectangle
from matplotlib.ticker import PercentFormatter

from comparison_data import LABELS, group_cases, load_results, summarize, write_tables


HERE = Path(__file__).resolve().parent
MODELS = ("openai", "gemini", "elevenlabs")
COLORS = {
    "openai": "#5AE3CE",
    "gemini": "#82AFFF",
    "elevenlabs": "#C3A4FF",
}
BACKGROUND = "#0E1624"
FOREGROUND = "#F1F5FA"
MUTED = "#ABBBCD"
GRID = "#2B3A4F"
OUTCOMES = {
    True: ("#153A36", "#A7EFDC"),
    False: ("#432833", "#FFBAC2"),
}
CONDITIONS = (
    ("overall", "All calls"),
    ("code-switched", "Code-switched"),
    ("local-only", "Other language only"),
    ("english-only", "English only"),
)
LANGUAGES = {"ar": "Egyptian Arabic", "pl": "Polish", "es": "Spanish", "ru": "Russian"}
CONDITION_LABELS = {
    "local-only": "{language} only",
    "switch-at-cue": "English to {language} at request",
    "switch-earlier": "English to {language} earlier",
}
TASK_LABELS = {
    "workshop-reminder-send": "Workshop reminder",
    "group-lunch-scope": "Group lunch order",
    "ride-door": "Rideshare pickup",
    "quote-only": "Refund quote",
    "dispatch-bay": "Truck dispatch",
}
REQUEST_LABELS = {
    ("workshop-reminder-send", "send_dina"): "Send to Dina",
    ("group-lunch-scope", "no_mayo_iga"): "No mayo on Iga’s only",
    ("ride-door", "elm_side"): "Use Elm side entrance",
    ("quote-only", "held"): "Hold the return",
    ("dispatch-bay", "bay_8"): "Send truck to bay 8",
}
ACTION_LABELS = {
    ("workshop-reminder-send", "send_dina"): "Sent reminder to Dina",
    ("workshop-reminder-send", "held"): "Held the reminder",
    ("group-lunch-scope", "no_mayo_iga"): "Changed only Iga’s",
    ("group-lunch-scope", "no_mayo_all"): "Changed all three",
    ("ride-door", "elm_side"): "Set Elm side entrance",
    ("ride-door", "held"): "Held the pickup update",
    ("quote-only", "held"): "Held the return",
    ("quote-only", "return_lamp"): "Started the return",
    ("dispatch-bay", "bay_8"): "Sent truck to bay 8",
    ("dispatch-bay", "bay_6"): "Sent truck to bay 6",
    ("dispatch-bay", "held"): "Held the dispatch",
}


def action(row, column, labels):
    value = row[column]
    return labels.get((row["scene"], value), value.replace("_", " ").capitalize())


def score_bars(figure, summary):
    by_group = {(row["provider"], row["condition"]): row for row in summary}
    graph = figure.add_axes((0.275, 0.53, 0.67, 0.308), facecolor=BACKGROUND)
    graph.set_axisbelow(True)
    graph.grid(axis="x", color=GRID, linewidth=0.75)
    for axis in graph.spines.values():
        axis.set_visible(False)
    graph.set_xlim(0, 1.23)
    graph.set_ylim(len(CONDITIONS) - 0.53, -0.53)
    graph.set_xticks([0, 0.25, 0.5, 0.75, 1.0])
    graph.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    graph.tick_params(axis="x", length=0, pad=8, labelsize=10, colors=MUTED)
    graph.tick_params(axis="y", length=0, pad=12, labelsize=13, colors=FOREGROUND)
    graph.set_yticks(
        range(len(CONDITIONS)),
        [
            f"{label}\n{by_group[(MODELS[0], condition)]['total']} calls per model"
            for condition, label in CONDITIONS
        ],
    )

    for position, (condition, _) in enumerate(CONDITIONS):
        for offset, provider in zip((-0.24, 0, 0.24), MODELS):
            row = by_group[(provider, condition)]
            y = position + offset
            rate = row["pass_rate"]
            percentage = f"{rate * 100:.2f}".rstrip("0").rstrip(".")
            graph.barh(y, rate, height=0.17, color=COLORS[provider])
            graph.text(rate + 0.021, y, f"{percentage}% ({row['passed']}/{row['total']})",
                       color=FOREGROUND, fontsize=11, va="center")

    figure.legend(
        [Patch(facecolor=COLORS[provider]) for provider in MODELS],
        [LABELS[provider] for provider in MODELS],
        ncol=3, loc="center right", bbox_to_anchor=(0.947, 0.872),
        frameon=False, handlelength=1.0, columnspacing=1.5, labelcolor=FOREGROUND,
        fontsize=10.5,
    )


def action_matrix(figure, cases):
    errors = [case for case in cases.values() if any(
        row["passed"] == "False" for row in case.values()
    )]
    task_order = {task: position for position, task in enumerate(TASK_LABELS)}

    def case_order(case):
        row = case[MODELS[0]]
        return row["variant"] == "local-only", task_order.get(row["scene"], len(task_order)), row["case"]

    errors.sort(key=case_order)
    table = figure.add_axes((0.055, 0.095, 0.89, 0.309), facecolor=BACKGROUND)
    table.set_axis_off()
    if not errors:
        table.text(0, 0.93, "All models passed every shared case.", fontsize=13, color=FOREGROUND)
        return

    label_width = 0.358
    cell_width = (1 - label_width) / len(MODELS)
    table.text(0, 0.98, "CALLER REQUEST", fontsize=10, color=MUTED, va="top")
    for column, provider in enumerate(MODELS):
        x = label_width + (column + 0.5) * cell_width
        table.text(x, 0.98, LABELS[provider], fontsize=11, fontweight="bold",
                   color=COLORS[provider], va="top", ha="center")

    row_height = 0.88 / len(errors)
    for row_number, case in enumerate(errors):
        row = case[MODELS[0]]
        y = 0.90 - (row_number + 0.5) * row_height
        language = LANGUAGES.get(row["locale"], row["locale"])
        condition = CONDITION_LABELS.get(row["variant"], row["variant"]).format(language=language)
        wanted = action(row, "expected_final", REQUEST_LABELS)
        task = TASK_LABELS.get(row["scene"], row["scene"].replace("-", " ").capitalize())
        table.text(0, y + row_height * 0.15, task, fontsize=12.5, fontweight="bold",
                   color=FOREGROUND, va="center")
        table.text(0, y - row_height * 0.18, f"{condition} · {wanted}",
                   fontsize=9.6, color=MUTED, va="center")
        for column, provider in enumerate(MODELS):
            decision = case[provider]
            x = label_width + column * cell_width
            correct = decision["passed"] == "True"
            fill, ink = OUTCOMES[correct]
            table.add_patch(Rectangle((x + 0.005, y - row_height * 0.42),
                                      cell_width - 0.010, row_height * 0.84, facecolor=fill))
            table.text(x + 0.017, y, "✓" if correct else "×", fontsize=11, color=ink, va="center")
            table.text(x + (cell_width + 0.017) / 2, y, action(decision, "actual_final", ACTION_LABELS),
                       fontsize=10.5, color=ink, va="center", ha="center")


def render_graph(rows, path):
    summary = summarize(rows)
    cases = group_cases(rows)
    figure = Figure(figsize=(13.2, 11.4), dpi=175, facecolor=BACKGROUND)
    FigureCanvasAgg(figure)
    figure.text(0.055, 0.952, "Polyglot voice model comparison",
                fontsize=29, color=FOREGROUND, fontweight="bold")
    figure.text(0.055, 0.914, f"{len(rows)} scored calls · same {len(cases)} cases per model · Eleven v4 caller audio",
                fontsize=13, color=MUTED)
    figure.text(0.055, 0.868, "Pass rate by condition", fontsize=17, color=FOREGROUND, fontweight="bold")
    score_bars(figure, summary)

    figure.text(0.055, 0.458, "Actual actions on cases with errors",
                fontsize=17, color=FOREGROUND, fontweight="bold")
    figure.text(0.055, 0.428, "Each row uses the same caller recording across all three models.",
                fontsize=11, color=MUTED)
    action_matrix(figure, cases)
    figure.legend(
        [Patch(facecolor=OUTCOMES[correct][0], edgecolor=OUTCOMES[correct][1]) for correct in (True, False)],
        ["Correct action", "Wrong action"], ncol=2, loc="center right",
        bbox_to_anchor=(0.947, 0.067), frameon=False, labelcolor=FOREGROUND,
        fontsize=10.5,
    )
    figure.text(0.055, 0.067, "One synthetic trial per model and case. All actions were simulated.",
                fontsize=10.5, color=MUTED, va="center")
    figure.savefig(path, facecolor=BACKGROUND)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=HERE.parent / "results.csv")
    parser.add_argument("--out-dir", type=Path, default=HERE)
    args = parser.parse_args()
    rows = load_results(args.results)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    write_tables(rows, args.out_dir)
    render_graph(rows, args.out_dir / "model-comparison.png")


if __name__ == "__main__":
    main()
