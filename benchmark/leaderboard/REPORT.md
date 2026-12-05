# Polyglot unified leaderboard

One benchmark, three slices. Per-call metric = **strict all-pass** (every expected field correct, correct next action, exactly one submission on the final turn; revenue slice: final CRM state all-pass). Primary score = language-robust pass (case passes in all four conditions); secondary = mean per-call all-pass over trial-1 voice calls. Intervals are Wilson 95%. Only complete-coverage systems are ranked.

Slices: **exact** = hard_v3, hard_v3b, hard_v4 (136 calls/system); **semantic** = hard (48 calls/system); **revenue** = revenue_state (24 calls/system)

Exact slice excludes only cases tagged `relative_date` (design decision from each dataset's `analysis.json`; the date-anchor confound is explained in `benchmark/hard_v3_results/REPORT.md`).

## Leaderboard (voice systems, ranked by Polyglot score)

**Polyglot score** = fraction of cases passed in ALL four conditions (english, mixed, intra, native) with strict all-pass (n = cases). Per-call all-pass (n = calls) is the secondary column.

| rank | system | coverage | Polyglot score (language-robust) [95% CI] | n cases | per-call all-pass [95% CI] | n calls |
|---|---|---|---|---|---|---|
| 1 | gemini-live-gemini-3.1-flash-live-preview | 208/208 | 0.769 [0.64, 0.86] | 52 | 0.918 [0.87, 0.95] | 208 |
| 2 | gemini-live-gemini-4-live | 208/208 | 0.635 [0.50, 0.75] | 52 | 0.851 [0.80, 0.89] | 208 |
| 3 | gemini-live-gemini-3.8-live | 208/208 | 0.558 [0.42, 0.68] | 52 | 0.846 [0.79, 0.89] | 208 |
| 4 | deepgram-agent-gpt-4.1-mini | 208/208 | 0.250 [0.15, 0.38] | 52 | 0.572 [0.50, 0.64] | 208 |

## Language-robust pass by slice (cases passing all four conditions; [95% CI] n=cases)

| system | exact | semantic | revenue | exact:hard_v3 | exact:hard_v3b | exact:hard_v4 |
|---|---|---|---|---|---|---|
| deepgram-agent-gpt-4.1-mini | 0.147 [0.06, 0.30] n=34 | 0.417 [0.19, 0.68] n=12 | 0.500 [0.19, 0.81] n=6 | 0.100 [0.02, 0.40] n=10 | 0.167 [0.05, 0.45] n=12 | 0.167 [0.05, 0.45] n=12 |
| gemini-live-gemini-3.1-flash-live-preview | 0.794 [0.63, 0.90] n=34 | 0.667 [0.39, 0.86] n=12 | 0.833 [0.44, 0.97] n=6 | 0.800 [0.49, 0.94] n=10 | 0.917 [0.65, 0.99] n=12 | 0.667 [0.39, 0.86] n=12 |
| gemini-live-gemini-3.8-live | 0.588 [0.42, 0.74] n=34 | 0.583 [0.32, 0.81] n=12 | 0.333 [0.10, 0.70] n=6 | 0.500 [0.24, 0.76] n=10 | 0.667 [0.39, 0.86] n=12 | 0.583 [0.32, 0.81] n=12 |
| gemini-live-gemini-4-live | 0.618 [0.45, 0.76] n=34 | 0.750 [0.47, 0.91] n=12 | 0.500 [0.19, 0.81] n=6 | 0.400 [0.17, 0.69] n=10 | 0.750 [0.47, 0.91] n=12 | 0.667 [0.39, 0.86] n=12 |
| text-control-gemini-3.8-live (text, non-voice) | 0.794 [0.63, 0.90] n=34 | 0.833 [0.55, 0.95] n=12 | - | 0.800 [0.49, 0.94] n=10 | 0.917 [0.65, 0.99] n=12 | 0.667 [0.39, 0.86] n=12 |

## Per-call all-pass by slice ([95% CI] n=calls)

| system | exact | semantic | revenue | exact:hard_v3 | exact:hard_v3b | exact:hard_v4 |
|---|---|---|---|---|---|---|
| deepgram-agent-gpt-4.1-mini | 0.471 [0.39, 0.55] n=136 | 0.750 [0.61, 0.85] n=48 | 0.792 [0.60, 0.91] n=24 | 0.450 [0.31, 0.60] n=40 | 0.646 [0.50, 0.77] n=48 | 0.312 [0.20, 0.45] n=48 |
| gemini-live-gemini-3.1-flash-live-preview | 0.941 [0.89, 0.97] n=136 | 0.854 [0.73, 0.93] n=48 | 0.917 [0.74, 0.98] n=24 | 0.950 [0.83, 0.99] n=40 | 0.958 [0.86, 0.99] n=48 | 0.917 [0.80, 0.97] n=48 |
| gemini-live-gemini-3.8-live | 0.860 [0.79, 0.91] n=136 | 0.854 [0.73, 0.93] n=48 | 0.750 [0.55, 0.88] n=24 | 0.850 [0.71, 0.93] n=40 | 0.854 [0.73, 0.93] n=48 | 0.875 [0.75, 0.94] n=48 |
| gemini-live-gemini-4-live | 0.853 [0.78, 0.90] n=136 | 0.917 [0.80, 0.97] n=48 | 0.708 [0.51, 0.85] n=24 | 0.800 [0.65, 0.90] n=40 | 0.854 [0.73, 0.93] n=48 | 0.896 [0.78, 0.95] n=48 |
| text-control-gemini-3.8-live (text, non-voice) | 0.941 [0.89, 0.97] n=136 | 0.917 [0.80, 0.97] n=48 | - | 0.950 [0.83, 0.99] n=40 | 0.979 [0.89, 1.00] n=48 | 0.896 [0.78, 0.95] n=48 |

## Exact slice: pass@1 vs pass^k over repeated trials

> Per dataset, only trials complete for every case count (k shown). pass^k = fraction of case x variant calls that pass strict all-pass in ALL k trials; mean = average pass rate over the k trials; pass@1 = trial 1 on the same calls.

| system | dataset | k | n calls | pass@1 | mean over k trials | pass^k |
|---|---|---|---|---|---|---|
| gemini-live-gemini-3.1-flash-live-preview | hard_v3 | 2 | 40 | 0.950 | 0.963 | 0.950 |
| gemini-live-gemini-3.8-live | hard_v3 | 3 | 40 | 0.850 | 0.825 | 0.750 |
| gemini-live-gemini-3.8-live | hard_v3b | 2 | 48 | 0.854 | 0.854 | 0.833 |
| gemini-live-gemini-4-live | hard_v3 | 2 | 40 | 0.800 | 0.787 | 0.725 |

## By condition (pooled over slices; all-pass [95% CI] n)

| system | english | mixed | intra | native |
|---|---|---|---|---|
| deepgram-agent-gpt-4.1-mini | 0.750 [0.62, 0.85] n=52 | 0.615 [0.48, 0.74] n=52 | 0.519 [0.39, 0.65] n=52 | 0.404 [0.28, 0.54] n=52 |
| gemini-live-gemini-3.1-flash-live-preview | 0.942 [0.84, 0.98] n=52 | 0.942 [0.84, 0.98] n=52 | 0.942 [0.84, 0.98] n=52 | 0.846 [0.72, 0.92] n=52 |
| gemini-live-gemini-3.8-live | 0.885 [0.77, 0.95] n=52 | 0.923 [0.82, 0.97] n=52 | 0.750 [0.62, 0.85] n=52 | 0.827 [0.70, 0.91] n=52 |
| gemini-live-gemini-4-live | 0.865 [0.75, 0.93] n=52 | 0.904 [0.79, 0.96] n=52 | 0.827 [0.70, 0.91] n=52 | 0.808 [0.68, 0.89] n=52 |
| text-control-gemini-3.8-live (text, non-voice) | 1.000 [0.92, 1.00] n=46 | 0.913 [0.80, 0.97] n=46 | 0.913 [0.80, 0.97] n=46 | 0.913 [0.80, 0.97] n=46 |

## Slice x condition (all-pass k/n)

| system | slice | english | mixed | intra | native |
|---|---|---|---|---|---|
| deepgram-agent-gpt-4.1-mini | exact | 23/34 | 17/34 | 13/34 | 11/34 |
| deepgram-agent-gpt-4.1-mini | semantic | 10/12 | 10/12 | 10/12 | 6/12 |
| deepgram-agent-gpt-4.1-mini | revenue | 6/6 | 5/6 | 4/6 | 4/6 |
| gemini-live-gemini-3.1-flash-live-preview | exact | 32/34 | 32/34 | 33/34 | 31/34 |
| gemini-live-gemini-3.1-flash-live-preview | semantic | 11/12 | 11/12 | 11/12 | 8/12 |
| gemini-live-gemini-3.1-flash-live-preview | revenue | 6/6 | 6/6 | 5/6 | 5/6 |
| gemini-live-gemini-3.8-live | exact | 30/34 | 32/34 | 25/34 | 30/34 |
| gemini-live-gemini-3.8-live | semantic | 10/12 | 12/12 | 10/12 | 9/12 |
| gemini-live-gemini-3.8-live | revenue | 6/6 | 4/6 | 4/6 | 4/6 |
| gemini-live-gemini-4-live | exact | 28/34 | 32/34 | 27/34 | 29/34 |
| gemini-live-gemini-4-live | semantic | 12/12 | 11/12 | 11/12 | 10/12 |
| gemini-live-gemini-4-live | revenue | 5/6 | 4/6 | 5/6 | 3/6 |
| text-control-gemini-3.8-live | exact | 34/34 | 31/34 | 31/34 | 32/34 |
| text-control-gemini-3.8-live | semantic | 12/12 | 11/12 | 11/12 | 10/12 |

> Text-control rows are a non-voice diagnostic (gold caller text, clean text only, no revenue slice); they are excluded from the ranking.
