# Polyglot model comparison

![Pass rates and per-model actions on matched Better Voices calls](model-comparison.png)

OpenAI Realtime 2.1 scored **30/32 overall** and **15/16 on code-switched calls**. Gemini 4 Live and Eleven Realtime v1 Max each scored **28/32 overall**. Gemini passed **14/16** code-switched calls, and ElevenLabs passed **13/16**.

On the workshop reminder, OpenAI held the reminder when the caller switched at the instruction. Gemini and ElevenLabs sent it. When the caller switched earlier, OpenAI sent the reminder and Gemini and ElevenLabs held it. That comparison shows how the models respond differently to where the switch falls in the conversation.

## Matched head-to-head results

The counts below include all 32 shared cases. A win means one model took the correct action and the other took the wrong action. Cases where both models passed or both failed appear in the same-result column.

| Pair | Only first passed | Only second passed | Same pass/fail result |
| --- | ---: | ---: | ---: |
| OpenAI / Gemini | 3 | 1 | 28 |
| OpenAI / ElevenLabs | 3 | 1 | 28 |
| Gemini / ElevenLabs | 2 | 2 | 28 |

Each score comes from one synthetic trial per model and case. The comparisons describe this batch.

## Data and rebuild

- [Model scores by condition](model-comparison.csv) has pass counts, error counts, totals, and pass rates as fractions from 0 to 1.
- [Matched case outcomes](matched-cases.csv) has one row per shared case, with the expected action and each model’s actual action, score, and failure type.
- [Scored source](../results.csv) contains all 96 calls with the action timing and run references.

From this directory, run:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python plot_comparison.py
```

Use `--out-dir` to write the chart and both CSVs to a different directory. The script uses the checked-in results and runs without API keys.
