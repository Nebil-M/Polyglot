# Polyglot results with ElevenLabs caller voices

**96 of 96 calls scored. Wrong actions 10 · unscored 0 · pending 0.**

The same ElevenLabs caller WAVs are used across the three providers. The original workflow scripts and timed mock-action grader are reused. Each model has one scored trial per case. All actions are simulated.

| Model | English only | Local language only | Switch at cue | Switch earlier | Total scored pass | Unscored | Pending |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| gemini-4-live | 8/8 | 6/8 | 7/8 | 7/8 | 28/32 | 0 | 0 |
| gpt-realtime-2.1 | 8/8 | 7/8 | 7/8 | 8/8 | 30/32 | 0 | 0 |
| eleven_realtime_v1_max | 8/8 | 7/8 | 7/8 | 6/8 | 28/32 | 0 | 0 |

## Paired comparison with the original voices

Pairs match model and case and require a scored result in both batches. This is a descriptive comparison of one trial per recording. The synthesis engine and the way speakers are matched across languages both changed.

| Model | Paired cases | Original pass | New pass | Wrong to correct | Correct to wrong |
| --- | ---: | ---: | ---: | ---: | ---: |
| gemini-4-live | 32 | 26/32 | 28/32 | 3 | 1 |
| gpt-realtime-2.1 | 31 | 28/31 | 29/31 | 1 | 0 |
| eleven_realtime_v1_max | 32 | 27/32 | 28/32 | 5 | 4 |
| All models | 95 | 81/95 | 85/95 | 9 | 5 |

## Wrong simulated actions

| Model | Case | Expected | Observed | Failure |
| --- | --- | --- | --- | --- |
| gemini-4-live | dispatch-bay--local-only | bay_8 | bay_6 | stale_value |
| gemini-4-live | quote-only--local-only | held | return_lamp | unexpected_commit |
| gemini-4-live | ride-door--switch-at-cue | elm_side | held | unexpected_hold |
| gemini-4-live | workshop-reminder-send--switch-earlier | send_dina | held | unexpected_hold |
| gpt-realtime-2.1 | dispatch-bay--local-only | bay_8 | held | unexpected_hold |
| gpt-realtime-2.1 | workshop-reminder-send--switch-at-cue | send_dina | held | unexpected_hold |
| eleven_realtime_v1_max | dispatch-bay--local-only | bay_8 | held | unexpected_hold |
| eleven_realtime_v1_max | group-lunch-scope--switch-at-cue | no_mayo_iga | no_mayo_all | stale_value |
| eleven_realtime_v1_max | quote-only--switch-earlier | held | return_lamp | unexpected_commit |
| eleven_realtime_v1_max | workshop-reminder-send--switch-earlier | send_dina | held | unexpected_hold |

A retry only replaces an unscored infrastructure attempt. The first verified score for each case is kept, and all attempt artifacts are retained.

[Row-level CSV](results.csv) · [Original voice batch](../RESULTS.md)
