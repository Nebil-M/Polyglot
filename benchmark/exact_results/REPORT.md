# polyglot-hard-v3-exact + polyglot-hard-v3b-exact + polyglot-hard-v4-stacked system comparison

> `text-control-*` rows are a non-voice diagnostic: gold caller texts as text input (attribution control), not audio.

## Coverage

| system | kind | trial | ok | technical_failure | calls |
|---|---|---|---|---|---|
| deepgram-agent-gpt-4.1-mini | voice | 1 | 144 | 0 | 144 |
| deepgram-agent-gpt-4.1-mini | voice | 2 | 32 | 0 | 32 |
| gemini-live-gemini-3.1-flash-live-preview | voice | 1 | 144 | 0 | 144 |
| gemini-live-gemini-3.1-flash-live-preview | voice | 2 | 5 | 0 | 5 |
| gemini-live-gemini-3.1-flash-live-preview | voice | 3 | 48 | 0 | 48 |
| gemini-live-gemini-3.8-live | voice | 1 | 144 | 0 | 144 |
| gemini-live-gemini-3.8-live | voice | 2 | 96 | 0 | 96 |
| gemini-live-gemini-3.8-live | voice | 3 | 48 | 0 | 48 |
| gemini-live-gemini-4-live | voice | 1 | 144 | 0 | 144 |
| gemini-live-gemini-4-live | voice | 2 | 68 | 0 | 68 |
| gemini-live-gemini-4-live | voice | 3 | 47 | 1 | 48 |
| text-control-gemini-3.8-live | text | 1 | 144 | 0 | 144 |

## Headline metrics (trial 1, complete english/mixed/intra/native quadruples only)

> `target_pass (strict)` = target fields exact AND exactly one submission on the final turn (headline). `lenient` = the last submission's target fields are correct regardless of turn or submission count. `protocol_only_fail` = lenient pass but strict fail.

> Headline analysis excludes only the 2 cases tagged `relative_date`: x-relative-date-ar-levantine, x-weekday-shift-pl (design decision, applied symmetrically to all systems and variants; every other case, including all other `exact_value` cases, is included). The two relative_date cases are confounded by the artificial "Today is Monday, March 15, 2027" anchor in the deal_desk policy, which conflicts with the models' real clock (e.g. gemini-4-live resolves dates against Dec 2026 in every condition including English). Excluded from headline metrics on design grounds, symmetric across systems and variants; raw values retained. No exclusions; v3b avoids relative dates. No exclusions. Raw results including them are in a section below.

| system | kind | variant | n | target_pass (strict) | lenient | protocol_only_fail | action_correct | all_pass | raw_score |
|---|---|---|---|---|---|---|---|---|---|
| deepgram-agent-gpt-4.1-mini | voice | english | 34 | 0.824 | 0.824 | 0 | 0.971 | 0.676 | 0.958 |
| deepgram-agent-gpt-4.1-mini | voice | mixed | 34 | 0.559 | 0.559 | 0 | 0.882 | 0.500 | 0.918 |
| deepgram-agent-gpt-4.1-mini | voice | intra | 34 | 0.471 | 0.471 | 0 | 0.765 | 0.382 | 0.814 |
| deepgram-agent-gpt-4.1-mini | voice | native | 34 | 0.559 | 0.559 | 0 | 0.824 | 0.324 | 0.784 |
| gemini-live-gemini-3.1-flash-live-preview | voice | english | 34 | 0.941 | 0.941 | 0 | 1.000 | 0.941 | 0.993 |
| gemini-live-gemini-3.1-flash-live-preview | voice | mixed | 34 | 0.941 | 0.941 | 0 | 1.000 | 0.941 | 0.993 |
| gemini-live-gemini-3.1-flash-live-preview | voice | intra | 34 | 0.971 | 0.971 | 0 | 1.000 | 0.971 | 0.997 |
| gemini-live-gemini-3.1-flash-live-preview | voice | native | 34 | 1.000 | 1.000 | 0 | 1.000 | 0.912 | 0.990 |
| gemini-live-gemini-3.8-live | voice | english | 34 | 0.882 | 0.912 | 1 | 0.971 | 0.882 | 0.958 |
| gemini-live-gemini-3.8-live | voice | mixed | 34 | 0.941 | 0.941 | 0 | 1.000 | 0.941 | 0.993 |
| gemini-live-gemini-3.8-live | voice | intra | 34 | 0.735 | 0.735 | 0 | 1.000 | 0.735 | 0.971 |
| gemini-live-gemini-3.8-live | voice | native | 34 | 0.941 | 0.941 | 0 | 1.000 | 0.882 | 0.987 |
| gemini-live-gemini-4-live | voice | english | 34 | 0.882 | 0.882 | 0 | 1.000 | 0.824 | 0.980 |
| gemini-live-gemini-4-live | voice | mixed | 34 | 0.941 | 0.941 | 0 | 0.971 | 0.941 | 0.967 |
| gemini-live-gemini-4-live | voice | intra | 34 | 0.794 | 0.794 | 0 | 0.971 | 0.794 | 0.967 |
| gemini-live-gemini-4-live | voice | native | 34 | 0.912 | 0.912 | 0 | 1.000 | 0.853 | 0.984 |
| text-control-gemini-3.8-live | text | english | 34 | 1.000 | 1.000 | 0 | 1.000 | 1.000 | 1.000 |
| text-control-gemini-3.8-live | text | mixed | 34 | 0.912 | 0.912 | 0 | 1.000 | 0.912 | 0.990 |
| text-control-gemini-3.8-live | text | intra | 34 | 0.941 | 0.971 | 1 | 0.971 | 0.912 | 0.964 |
| text-control-gemini-3.8-live | text | native | 34 | 0.941 | 0.941 | 0 | 1.000 | 0.941 | 0.993 |

## Paired discordance (exact two-sided McNemar binomial, descriptive)

| system | contrast | n | ref_pass_other_fail | other_pass_ref_fail | p |
|---|---|---|---|---|---|
| deepgram-agent-gpt-4.1-mini | english→mixed | 34 | 11 | 2 | 0.0225 |
| deepgram-agent-gpt-4.1-mini | english→intra | 34 | 12 | 0 | 0.0005 |
| deepgram-agent-gpt-4.1-mini | english→native | 34 | 10 | 1 | 0.0117 |
| deepgram-agent-gpt-4.1-mini | native→mixed | 34 | 5 | 5 | 1.0000 |
| gemini-live-gemini-3.1-flash-live-preview | english→mixed | 34 | 2 | 2 | 1.0000 |
| gemini-live-gemini-3.1-flash-live-preview | english→intra | 34 | 1 | 2 | 1.0000 |
| gemini-live-gemini-3.1-flash-live-preview | english→native | 34 | 0 | 2 | 0.5000 |
| gemini-live-gemini-3.1-flash-live-preview | native→mixed | 34 | 2 | 0 | 0.5000 |
| gemini-live-gemini-3.8-live | english→mixed | 34 | 1 | 3 | 0.6250 |
| gemini-live-gemini-3.8-live | english→intra | 34 | 8 | 3 | 0.2266 |
| gemini-live-gemini-3.8-live | english→native | 34 | 1 | 3 | 0.6250 |
| gemini-live-gemini-3.8-live | native→mixed | 34 | 0 | 0 | 1.0000 |
| gemini-live-gemini-4-live | english→mixed | 34 | 1 | 3 | 0.6250 |
| gemini-live-gemini-4-live | english→intra | 34 | 6 | 3 | 0.5078 |
| gemini-live-gemini-4-live | english→native | 34 | 2 | 3 | 1.0000 |
| gemini-live-gemini-4-live | native→mixed | 34 | 1 | 2 | 1.0000 |
| text-control-gemini-3.8-live | english→mixed | 34 | 3 | 0 | 0.2500 |
| text-control-gemini-3.8-live | english→intra | 34 | 2 | 0 | 0.5000 |
| text-control-gemini-3.8-live | english→native | 34 | 2 | 0 | 0.5000 |
| text-control-gemini-3.8-live | native→mixed | 34 | 2 | 1 | 1.0000 |

## By domain (complete quadruples)

| value | system | kind | variant | n | target_pass | action_correct |
|---|---|---|---|---|---|---|
| deal_desk | deepgram-agent-gpt-4.1-mini | voice | english | 34 | 0.824 | 0.971 |
| deal_desk | deepgram-agent-gpt-4.1-mini | voice | mixed | 34 | 0.559 | 0.882 |
| deal_desk | deepgram-agent-gpt-4.1-mini | voice | intra | 34 | 0.471 | 0.765 |
| deal_desk | deepgram-agent-gpt-4.1-mini | voice | native | 34 | 0.559 | 0.824 |
| deal_desk | gemini-live-gemini-3.1-flash-live-preview | voice | english | 34 | 0.941 | 1.000 |
| deal_desk | gemini-live-gemini-3.1-flash-live-preview | voice | mixed | 34 | 0.941 | 1.000 |
| deal_desk | gemini-live-gemini-3.1-flash-live-preview | voice | intra | 34 | 0.971 | 1.000 |
| deal_desk | gemini-live-gemini-3.1-flash-live-preview | voice | native | 34 | 1.000 | 1.000 |
| deal_desk | gemini-live-gemini-3.8-live | voice | english | 34 | 0.882 | 0.971 |
| deal_desk | gemini-live-gemini-3.8-live | voice | mixed | 34 | 0.941 | 1.000 |
| deal_desk | gemini-live-gemini-3.8-live | voice | intra | 34 | 0.735 | 1.000 |
| deal_desk | gemini-live-gemini-3.8-live | voice | native | 34 | 0.941 | 1.000 |
| deal_desk | gemini-live-gemini-4-live | voice | english | 34 | 0.882 | 1.000 |
| deal_desk | gemini-live-gemini-4-live | voice | mixed | 34 | 0.941 | 0.971 |
| deal_desk | gemini-live-gemini-4-live | voice | intra | 34 | 0.794 | 0.971 |
| deal_desk | gemini-live-gemini-4-live | voice | native | 34 | 0.912 | 1.000 |
| deal_desk | text-control-gemini-3.8-live | text | english | 34 | 1.000 | 1.000 |
| deal_desk | text-control-gemini-3.8-live | text | mixed | 34 | 0.912 | 1.000 |
| deal_desk | text-control-gemini-3.8-live | text | intra | 34 | 0.941 | 0.971 |
| deal_desk | text-control-gemini-3.8-live | text | native | 34 | 0.941 | 1.000 |

## By language pair (complete quadruples)

| value | system | kind | variant | n | target_pass | action_correct |
|---|---|---|---|---|---|---|
| ar-en | deepgram-agent-gpt-4.1-mini | voice | english | 11 | 0.818 | 1.000 |
| ar-en | deepgram-agent-gpt-4.1-mini | voice | mixed | 11 | 0.364 | 1.000 |
| ar-en | deepgram-agent-gpt-4.1-mini | voice | intra | 11 | 0.273 | 0.727 |
| ar-en | deepgram-agent-gpt-4.1-mini | voice | native | 11 | 0.273 | 0.636 |
| fr-en | deepgram-agent-gpt-4.1-mini | voice | english | 12 | 0.833 | 1.000 |
| fr-en | deepgram-agent-gpt-4.1-mini | voice | mixed | 12 | 0.750 | 1.000 |
| fr-en | deepgram-agent-gpt-4.1-mini | voice | intra | 12 | 0.667 | 1.000 |
| fr-en | deepgram-agent-gpt-4.1-mini | voice | native | 12 | 0.583 | 0.917 |
| pl-en | deepgram-agent-gpt-4.1-mini | voice | english | 11 | 0.818 | 0.909 |
| pl-en | deepgram-agent-gpt-4.1-mini | voice | mixed | 11 | 0.545 | 0.636 |
| pl-en | deepgram-agent-gpt-4.1-mini | voice | intra | 11 | 0.455 | 0.545 |
| pl-en | deepgram-agent-gpt-4.1-mini | voice | native | 11 | 0.818 | 0.909 |
| ar-en | gemini-live-gemini-3.1-flash-live-preview | voice | english | 11 | 1.000 | 1.000 |
| ar-en | gemini-live-gemini-3.1-flash-live-preview | voice | mixed | 11 | 1.000 | 1.000 |
| ar-en | gemini-live-gemini-3.1-flash-live-preview | voice | intra | 11 | 1.000 | 1.000 |
| ar-en | gemini-live-gemini-3.1-flash-live-preview | voice | native | 11 | 1.000 | 1.000 |
| fr-en | gemini-live-gemini-3.1-flash-live-preview | voice | english | 12 | 1.000 | 1.000 |
| fr-en | gemini-live-gemini-3.1-flash-live-preview | voice | mixed | 12 | 1.000 | 1.000 |
| fr-en | gemini-live-gemini-3.1-flash-live-preview | voice | intra | 12 | 0.917 | 1.000 |
| fr-en | gemini-live-gemini-3.1-flash-live-preview | voice | native | 12 | 1.000 | 1.000 |
| pl-en | gemini-live-gemini-3.1-flash-live-preview | voice | english | 11 | 0.818 | 1.000 |
| pl-en | gemini-live-gemini-3.1-flash-live-preview | voice | mixed | 11 | 0.818 | 1.000 |
| pl-en | gemini-live-gemini-3.1-flash-live-preview | voice | intra | 11 | 1.000 | 1.000 |
| pl-en | gemini-live-gemini-3.1-flash-live-preview | voice | native | 11 | 1.000 | 1.000 |
| ar-en | gemini-live-gemini-3.8-live | voice | english | 11 | 1.000 | 1.000 |
| ar-en | gemini-live-gemini-3.8-live | voice | mixed | 11 | 1.000 | 1.000 |
| ar-en | gemini-live-gemini-3.8-live | voice | intra | 11 | 0.636 | 1.000 |
| ar-en | gemini-live-gemini-3.8-live | voice | native | 11 | 1.000 | 1.000 |
| fr-en | gemini-live-gemini-3.8-live | voice | english | 12 | 0.833 | 0.917 |
| fr-en | gemini-live-gemini-3.8-live | voice | mixed | 12 | 0.833 | 1.000 |
| fr-en | gemini-live-gemini-3.8-live | voice | intra | 12 | 0.833 | 1.000 |
| fr-en | gemini-live-gemini-3.8-live | voice | native | 12 | 0.833 | 1.000 |
| pl-en | gemini-live-gemini-3.8-live | voice | english | 11 | 0.818 | 1.000 |
| pl-en | gemini-live-gemini-3.8-live | voice | mixed | 11 | 1.000 | 1.000 |
| pl-en | gemini-live-gemini-3.8-live | voice | intra | 11 | 0.727 | 1.000 |
| pl-en | gemini-live-gemini-3.8-live | voice | native | 11 | 1.000 | 1.000 |
| ar-en | gemini-live-gemini-4-live | voice | english | 11 | 0.818 | 1.000 |
| ar-en | gemini-live-gemini-4-live | voice | mixed | 11 | 0.818 | 0.909 |
| ar-en | gemini-live-gemini-4-live | voice | intra | 11 | 0.727 | 1.000 |
| ar-en | gemini-live-gemini-4-live | voice | native | 11 | 0.818 | 1.000 |
| fr-en | gemini-live-gemini-4-live | voice | english | 12 | 0.917 | 1.000 |
| fr-en | gemini-live-gemini-4-live | voice | mixed | 12 | 1.000 | 1.000 |
| fr-en | gemini-live-gemini-4-live | voice | intra | 12 | 0.917 | 1.000 |
| fr-en | gemini-live-gemini-4-live | voice | native | 12 | 1.000 | 1.000 |
| pl-en | gemini-live-gemini-4-live | voice | english | 11 | 0.909 | 1.000 |
| pl-en | gemini-live-gemini-4-live | voice | mixed | 11 | 1.000 | 1.000 |
| pl-en | gemini-live-gemini-4-live | voice | intra | 11 | 0.727 | 0.909 |
| pl-en | gemini-live-gemini-4-live | voice | native | 11 | 0.909 | 1.000 |
| ar-en | text-control-gemini-3.8-live | text | english | 11 | 1.000 | 1.000 |
| ar-en | text-control-gemini-3.8-live | text | mixed | 11 | 0.818 | 1.000 |
| ar-en | text-control-gemini-3.8-live | text | intra | 11 | 0.909 | 1.000 |
| ar-en | text-control-gemini-3.8-live | text | native | 11 | 0.909 | 1.000 |
| fr-en | text-control-gemini-3.8-live | text | english | 12 | 1.000 | 1.000 |
| fr-en | text-control-gemini-3.8-live | text | mixed | 12 | 0.917 | 1.000 |
| fr-en | text-control-gemini-3.8-live | text | intra | 12 | 1.000 | 1.000 |
| fr-en | text-control-gemini-3.8-live | text | native | 12 | 0.917 | 1.000 |
| pl-en | text-control-gemini-3.8-live | text | english | 11 | 1.000 | 1.000 |
| pl-en | text-control-gemini-3.8-live | text | mixed | 11 | 1.000 | 1.000 |
| pl-en | text-control-gemini-3.8-live | text | intra | 11 | 0.909 | 0.909 |
| pl-en | text-control-gemini-3.8-live | text | native | 11 | 1.000 | 1.000 |

## By dialect (complete quadruples)

| value | system | kind | variant | n | target_pass | action_correct |
|---|---|---|---|---|---|---|
| egyptian | deepgram-agent-gpt-4.1-mini | voice | english | 3 | 1.000 | 1.000 |
| egyptian | deepgram-agent-gpt-4.1-mini | voice | mixed | 3 | 0.667 | 1.000 |
| egyptian | deepgram-agent-gpt-4.1-mini | voice | intra | 3 | 0.000 | 1.000 |
| egyptian | deepgram-agent-gpt-4.1-mini | voice | native | 3 | 0.333 | 1.000 |
| gulf | deepgram-agent-gpt-4.1-mini | voice | english | 3 | 0.667 | 1.000 |
| gulf | deepgram-agent-gpt-4.1-mini | voice | mixed | 3 | 0.333 | 1.000 |
| gulf | deepgram-agent-gpt-4.1-mini | voice | intra | 3 | 0.667 | 0.667 |
| gulf | deepgram-agent-gpt-4.1-mini | voice | native | 3 | 0.333 | 1.000 |
| levantine | deepgram-agent-gpt-4.1-mini | voice | english | 2 | 1.000 | 1.000 |
| levantine | deepgram-agent-gpt-4.1-mini | voice | mixed | 2 | 0.000 | 1.000 |
| levantine | deepgram-agent-gpt-4.1-mini | voice | intra | 2 | 0.000 | 0.500 |
| levantine | deepgram-agent-gpt-4.1-mini | voice | native | 2 | 0.500 | 0.500 |
| msa | deepgram-agent-gpt-4.1-mini | voice | english | 3 | 0.667 | 1.000 |
| msa | deepgram-agent-gpt-4.1-mini | voice | mixed | 3 | 0.333 | 1.000 |
| msa | deepgram-agent-gpt-4.1-mini | voice | intra | 3 | 0.333 | 0.667 |
| msa | deepgram-agent-gpt-4.1-mini | voice | native | 3 | 0.000 | 0.000 |
| standard | deepgram-agent-gpt-4.1-mini | voice | english | 23 | 0.826 | 0.957 |
| standard | deepgram-agent-gpt-4.1-mini | voice | mixed | 23 | 0.652 | 0.826 |
| standard | deepgram-agent-gpt-4.1-mini | voice | intra | 23 | 0.565 | 0.783 |
| standard | deepgram-agent-gpt-4.1-mini | voice | native | 23 | 0.696 | 0.913 |
| egyptian | gemini-live-gemini-3.1-flash-live-preview | voice | english | 3 | 1.000 | 1.000 |
| egyptian | gemini-live-gemini-3.1-flash-live-preview | voice | mixed | 3 | 1.000 | 1.000 |
| egyptian | gemini-live-gemini-3.1-flash-live-preview | voice | intra | 3 | 1.000 | 1.000 |
| egyptian | gemini-live-gemini-3.1-flash-live-preview | voice | native | 3 | 1.000 | 1.000 |
| gulf | gemini-live-gemini-3.1-flash-live-preview | voice | english | 3 | 1.000 | 1.000 |
| gulf | gemini-live-gemini-3.1-flash-live-preview | voice | mixed | 3 | 1.000 | 1.000 |
| gulf | gemini-live-gemini-3.1-flash-live-preview | voice | intra | 3 | 1.000 | 1.000 |
| gulf | gemini-live-gemini-3.1-flash-live-preview | voice | native | 3 | 1.000 | 1.000 |
| levantine | gemini-live-gemini-3.1-flash-live-preview | voice | english | 2 | 1.000 | 1.000 |
| levantine | gemini-live-gemini-3.1-flash-live-preview | voice | mixed | 2 | 1.000 | 1.000 |
| levantine | gemini-live-gemini-3.1-flash-live-preview | voice | intra | 2 | 1.000 | 1.000 |
| levantine | gemini-live-gemini-3.1-flash-live-preview | voice | native | 2 | 1.000 | 1.000 |
| msa | gemini-live-gemini-3.1-flash-live-preview | voice | english | 3 | 1.000 | 1.000 |
| msa | gemini-live-gemini-3.1-flash-live-preview | voice | mixed | 3 | 1.000 | 1.000 |
| msa | gemini-live-gemini-3.1-flash-live-preview | voice | intra | 3 | 1.000 | 1.000 |
| msa | gemini-live-gemini-3.1-flash-live-preview | voice | native | 3 | 1.000 | 1.000 |
| standard | gemini-live-gemini-3.1-flash-live-preview | voice | english | 23 | 0.913 | 1.000 |
| standard | gemini-live-gemini-3.1-flash-live-preview | voice | mixed | 23 | 0.913 | 1.000 |
| standard | gemini-live-gemini-3.1-flash-live-preview | voice | intra | 23 | 0.957 | 1.000 |
| standard | gemini-live-gemini-3.1-flash-live-preview | voice | native | 23 | 1.000 | 1.000 |
| egyptian | gemini-live-gemini-3.8-live | voice | english | 3 | 1.000 | 1.000 |
| egyptian | gemini-live-gemini-3.8-live | voice | mixed | 3 | 1.000 | 1.000 |
| egyptian | gemini-live-gemini-3.8-live | voice | intra | 3 | 1.000 | 1.000 |
| egyptian | gemini-live-gemini-3.8-live | voice | native | 3 | 1.000 | 1.000 |
| gulf | gemini-live-gemini-3.8-live | voice | english | 3 | 1.000 | 1.000 |
| gulf | gemini-live-gemini-3.8-live | voice | mixed | 3 | 1.000 | 1.000 |
| gulf | gemini-live-gemini-3.8-live | voice | intra | 3 | 0.667 | 1.000 |
| gulf | gemini-live-gemini-3.8-live | voice | native | 3 | 1.000 | 1.000 |
| levantine | gemini-live-gemini-3.8-live | voice | english | 2 | 1.000 | 1.000 |
| levantine | gemini-live-gemini-3.8-live | voice | mixed | 2 | 1.000 | 1.000 |
| levantine | gemini-live-gemini-3.8-live | voice | intra | 2 | 1.000 | 1.000 |
| levantine | gemini-live-gemini-3.8-live | voice | native | 2 | 1.000 | 1.000 |
| msa | gemini-live-gemini-3.8-live | voice | english | 3 | 1.000 | 1.000 |
| msa | gemini-live-gemini-3.8-live | voice | mixed | 3 | 1.000 | 1.000 |
| msa | gemini-live-gemini-3.8-live | voice | intra | 3 | 0.000 | 1.000 |
| msa | gemini-live-gemini-3.8-live | voice | native | 3 | 1.000 | 1.000 |
| standard | gemini-live-gemini-3.8-live | voice | english | 23 | 0.826 | 0.957 |
| standard | gemini-live-gemini-3.8-live | voice | mixed | 23 | 0.913 | 1.000 |
| standard | gemini-live-gemini-3.8-live | voice | intra | 23 | 0.783 | 1.000 |
| standard | gemini-live-gemini-3.8-live | voice | native | 23 | 0.913 | 1.000 |
| egyptian | gemini-live-gemini-4-live | voice | english | 3 | 0.667 | 1.000 |
| egyptian | gemini-live-gemini-4-live | voice | mixed | 3 | 1.000 | 1.000 |
| egyptian | gemini-live-gemini-4-live | voice | intra | 3 | 0.667 | 1.000 |
| egyptian | gemini-live-gemini-4-live | voice | native | 3 | 0.667 | 1.000 |
| gulf | gemini-live-gemini-4-live | voice | english | 3 | 1.000 | 1.000 |
| gulf | gemini-live-gemini-4-live | voice | mixed | 3 | 1.000 | 1.000 |
| gulf | gemini-live-gemini-4-live | voice | intra | 3 | 1.000 | 1.000 |
| gulf | gemini-live-gemini-4-live | voice | native | 3 | 1.000 | 1.000 |
| levantine | gemini-live-gemini-4-live | voice | english | 2 | 1.000 | 1.000 |
| levantine | gemini-live-gemini-4-live | voice | mixed | 2 | 1.000 | 1.000 |
| levantine | gemini-live-gemini-4-live | voice | intra | 2 | 1.000 | 1.000 |
| levantine | gemini-live-gemini-4-live | voice | native | 2 | 1.000 | 1.000 |
| msa | gemini-live-gemini-4-live | voice | english | 3 | 0.667 | 1.000 |
| msa | gemini-live-gemini-4-live | voice | mixed | 3 | 0.333 | 0.667 |
| msa | gemini-live-gemini-4-live | voice | intra | 3 | 0.333 | 1.000 |
| msa | gemini-live-gemini-4-live | voice | native | 3 | 0.667 | 1.000 |
| standard | gemini-live-gemini-4-live | voice | english | 23 | 0.913 | 1.000 |
| standard | gemini-live-gemini-4-live | voice | mixed | 23 | 1.000 | 1.000 |
| standard | gemini-live-gemini-4-live | voice | intra | 23 | 0.826 | 0.957 |
| standard | gemini-live-gemini-4-live | voice | native | 23 | 0.957 | 1.000 |
| egyptian | text-control-gemini-3.8-live | text | english | 3 | 1.000 | 1.000 |
| egyptian | text-control-gemini-3.8-live | text | mixed | 3 | 0.667 | 1.000 |
| egyptian | text-control-gemini-3.8-live | text | intra | 3 | 1.000 | 1.000 |
| egyptian | text-control-gemini-3.8-live | text | native | 3 | 1.000 | 1.000 |
| gulf | text-control-gemini-3.8-live | text | english | 3 | 1.000 | 1.000 |
| gulf | text-control-gemini-3.8-live | text | mixed | 3 | 0.667 | 1.000 |
| gulf | text-control-gemini-3.8-live | text | intra | 3 | 1.000 | 1.000 |
| gulf | text-control-gemini-3.8-live | text | native | 3 | 1.000 | 1.000 |
| levantine | text-control-gemini-3.8-live | text | english | 2 | 1.000 | 1.000 |
| levantine | text-control-gemini-3.8-live | text | mixed | 2 | 1.000 | 1.000 |
| levantine | text-control-gemini-3.8-live | text | intra | 2 | 1.000 | 1.000 |
| levantine | text-control-gemini-3.8-live | text | native | 2 | 1.000 | 1.000 |
| msa | text-control-gemini-3.8-live | text | english | 3 | 1.000 | 1.000 |
| msa | text-control-gemini-3.8-live | text | mixed | 3 | 1.000 | 1.000 |
| msa | text-control-gemini-3.8-live | text | intra | 3 | 0.667 | 1.000 |
| msa | text-control-gemini-3.8-live | text | native | 3 | 0.667 | 1.000 |
| standard | text-control-gemini-3.8-live | text | english | 23 | 1.000 | 1.000 |
| standard | text-control-gemini-3.8-live | text | mixed | 23 | 0.957 | 1.000 |
| standard | text-control-gemini-3.8-live | text | intra | 23 | 0.957 | 0.957 |
| standard | text-control-gemini-3.8-live | text | native | 23 | 0.957 | 1.000 |

## By phenomenon (complete quadruples)

| value | system | kind | variant | n | target_pass | action_correct |
|---|---|---|---|---|---|---|
| code_switch_multi | deepgram-agent-gpt-4.1-mini | voice | english | 12 | 0.667 | 0.917 |
| code_switch_multi | deepgram-agent-gpt-4.1-mini | voice | mixed | 12 | 0.333 | 0.833 |
| code_switch_multi | deepgram-agent-gpt-4.1-mini | voice | intra | 12 | 0.250 | 0.583 |
| code_switch_multi | deepgram-agent-gpt-4.1-mini | voice | native | 12 | 0.333 | 0.750 |
| conditional_consent | deepgram-agent-gpt-4.1-mini | voice | english | 4 | 1.000 | 1.000 |
| conditional_consent | deepgram-agent-gpt-4.1-mini | voice | mixed | 4 | 0.750 | 1.000 |
| conditional_consent | deepgram-agent-gpt-4.1-mini | voice | intra | 4 | 0.750 | 0.750 |
| conditional_consent | deepgram-agent-gpt-4.1-mini | voice | native | 4 | 0.500 | 0.500 |
| currency | deepgram-agent-gpt-4.1-mini | voice | english | 8 | 0.875 | 1.000 |
| currency | deepgram-agent-gpt-4.1-mini | voice | mixed | 8 | 0.500 | 1.000 |
| currency | deepgram-agent-gpt-4.1-mini | voice | intra | 8 | 0.500 | 0.625 |
| currency | deepgram-agent-gpt-4.1-mini | voice | native | 8 | 0.625 | 0.875 |
| date | deepgram-agent-gpt-4.1-mini | voice | english | 6 | 1.000 | 1.000 |
| date | deepgram-agent-gpt-4.1-mini | voice | mixed | 6 | 0.667 | 1.000 |
| date | deepgram-agent-gpt-4.1-mini | voice | intra | 6 | 0.667 | 1.000 |
| date | deepgram-agent-gpt-4.1-mini | voice | native | 6 | 0.667 | 0.833 |
| digit_correction | deepgram-agent-gpt-4.1-mini | voice | english | 12 | 0.750 | 1.000 |
| digit_correction | deepgram-agent-gpt-4.1-mini | voice | mixed | 12 | 0.667 | 0.833 |
| digit_correction | deepgram-agent-gpt-4.1-mini | voice | intra | 12 | 0.417 | 0.750 |
| digit_correction | deepgram-agent-gpt-4.1-mini | voice | native | 12 | 0.583 | 0.750 |
| entity_identity | deepgram-agent-gpt-4.1-mini | voice | english | 5 | 1.000 | 1.000 |
| entity_identity | deepgram-agent-gpt-4.1-mini | voice | mixed | 5 | 0.400 | 0.800 |
| entity_identity | deepgram-agent-gpt-4.1-mini | voice | intra | 5 | 0.000 | 0.800 |
| entity_identity | deepgram-agent-gpt-4.1-mini | voice | native | 5 | 0.400 | 0.600 |
| exact_value | deepgram-agent-gpt-4.1-mini | voice | english | 34 | 0.824 | 0.971 |
| exact_value | deepgram-agent-gpt-4.1-mini | voice | mixed | 34 | 0.559 | 0.882 |
| exact_value | deepgram-agent-gpt-4.1-mini | voice | intra | 34 | 0.471 | 0.765 |
| exact_value | deepgram-agent-gpt-4.1-mini | voice | native | 34 | 0.559 | 0.824 |
| minimal_pair | deepgram-agent-gpt-4.1-mini | voice | english | 2 | 1.000 | 1.000 |
| minimal_pair | deepgram-agent-gpt-4.1-mini | voice | mixed | 2 | 1.000 | 0.500 |
| minimal_pair | deepgram-agent-gpt-4.1-mini | voice | intra | 2 | 1.000 | 0.500 |
| minimal_pair | deepgram-agent-gpt-4.1-mini | voice | native | 2 | 1.000 | 1.000 |
| multi_field_update | deepgram-agent-gpt-4.1-mini | voice | english | 2 | 1.000 | 1.000 |
| multi_field_update | deepgram-agent-gpt-4.1-mini | voice | mixed | 2 | 0.500 | 1.000 |
| multi_field_update | deepgram-agent-gpt-4.1-mini | voice | intra | 2 | 0.500 | 1.000 |
| multi_field_update | deepgram-agent-gpt-4.1-mini | voice | native | 2 | 0.500 | 1.000 |
| multi_revision | deepgram-agent-gpt-4.1-mini | voice | english | 16 | 0.750 | 0.938 |
| multi_revision | deepgram-agent-gpt-4.1-mini | voice | mixed | 16 | 0.438 | 0.875 |
| multi_revision | deepgram-agent-gpt-4.1-mini | voice | intra | 16 | 0.438 | 0.688 |
| multi_revision | deepgram-agent-gpt-4.1-mini | voice | native | 16 | 0.375 | 0.750 |
| native_numerals | deepgram-agent-gpt-4.1-mini | voice | english | 21 | 0.810 | 0.952 |
| native_numerals | deepgram-agent-gpt-4.1-mini | voice | mixed | 21 | 0.619 | 0.810 |
| native_numerals | deepgram-agent-gpt-4.1-mini | voice | intra | 21 | 0.429 | 0.762 |
| native_numerals | deepgram-agent-gpt-4.1-mini | voice | native | 21 | 0.571 | 0.905 |
| negation | deepgram-agent-gpt-4.1-mini | voice | english | 7 | 0.857 | 0.857 |
| negation | deepgram-agent-gpt-4.1-mini | voice | mixed | 7 | 0.286 | 0.857 |
| negation | deepgram-agent-gpt-4.1-mini | voice | intra | 7 | 0.286 | 0.714 |
| negation | deepgram-agent-gpt-4.1-mini | voice | native | 7 | 0.571 | 1.000 |
| stacked_values | deepgram-agent-gpt-4.1-mini | voice | english | 12 | 0.667 | 0.917 |
| stacked_values | deepgram-agent-gpt-4.1-mini | voice | mixed | 12 | 0.333 | 0.833 |
| stacked_values | deepgram-agent-gpt-4.1-mini | voice | intra | 12 | 0.250 | 0.583 |
| stacked_values | deepgram-agent-gpt-4.1-mini | voice | native | 12 | 0.333 | 0.750 |
| state_change | deepgram-agent-gpt-4.1-mini | voice | english | 1 | 1.000 | 1.000 |
| state_change | deepgram-agent-gpt-4.1-mini | voice | mixed | 1 | 1.000 | 1.000 |
| state_change | deepgram-agent-gpt-4.1-mini | voice | intra | 1 | 1.000 | 1.000 |
| state_change | deepgram-agent-gpt-4.1-mini | voice | native | 1 | 1.000 | 1.000 |
| withdrawn_instruction | deepgram-agent-gpt-4.1-mini | voice | english | 1 | 1.000 | 1.000 |
| withdrawn_instruction | deepgram-agent-gpt-4.1-mini | voice | mixed | 1 | 1.000 | 1.000 |
| withdrawn_instruction | deepgram-agent-gpt-4.1-mini | voice | intra | 1 | 1.000 | 1.000 |
| withdrawn_instruction | deepgram-agent-gpt-4.1-mini | voice | native | 1 | 1.000 | 1.000 |
| code_switch_multi | gemini-live-gemini-3.1-flash-live-preview | voice | english | 12 | 0.917 | 1.000 |
| code_switch_multi | gemini-live-gemini-3.1-flash-live-preview | voice | mixed | 12 | 0.917 | 1.000 |
| code_switch_multi | gemini-live-gemini-3.1-flash-live-preview | voice | intra | 12 | 0.917 | 1.000 |
| code_switch_multi | gemini-live-gemini-3.1-flash-live-preview | voice | native | 12 | 1.000 | 1.000 |
| conditional_consent | gemini-live-gemini-3.1-flash-live-preview | voice | english | 4 | 1.000 | 1.000 |
| conditional_consent | gemini-live-gemini-3.1-flash-live-preview | voice | mixed | 4 | 1.000 | 1.000 |
| conditional_consent | gemini-live-gemini-3.1-flash-live-preview | voice | intra | 4 | 1.000 | 1.000 |
| conditional_consent | gemini-live-gemini-3.1-flash-live-preview | voice | native | 4 | 1.000 | 1.000 |
| currency | gemini-live-gemini-3.1-flash-live-preview | voice | english | 8 | 1.000 | 1.000 |
| currency | gemini-live-gemini-3.1-flash-live-preview | voice | mixed | 8 | 1.000 | 1.000 |
| currency | gemini-live-gemini-3.1-flash-live-preview | voice | intra | 8 | 1.000 | 1.000 |
| currency | gemini-live-gemini-3.1-flash-live-preview | voice | native | 8 | 1.000 | 1.000 |
| date | gemini-live-gemini-3.1-flash-live-preview | voice | english | 6 | 1.000 | 1.000 |
| date | gemini-live-gemini-3.1-flash-live-preview | voice | mixed | 6 | 1.000 | 1.000 |
| date | gemini-live-gemini-3.1-flash-live-preview | voice | intra | 6 | 1.000 | 1.000 |
| date | gemini-live-gemini-3.1-flash-live-preview | voice | native | 6 | 1.000 | 1.000 |
| digit_correction | gemini-live-gemini-3.1-flash-live-preview | voice | english | 12 | 0.917 | 1.000 |
| digit_correction | gemini-live-gemini-3.1-flash-live-preview | voice | mixed | 12 | 0.917 | 1.000 |
| digit_correction | gemini-live-gemini-3.1-flash-live-preview | voice | intra | 12 | 1.000 | 1.000 |
| digit_correction | gemini-live-gemini-3.1-flash-live-preview | voice | native | 12 | 1.000 | 1.000 |
| entity_identity | gemini-live-gemini-3.1-flash-live-preview | voice | english | 5 | 0.800 | 1.000 |
| entity_identity | gemini-live-gemini-3.1-flash-live-preview | voice | mixed | 5 | 1.000 | 1.000 |
| entity_identity | gemini-live-gemini-3.1-flash-live-preview | voice | intra | 5 | 0.800 | 1.000 |
| entity_identity | gemini-live-gemini-3.1-flash-live-preview | voice | native | 5 | 1.000 | 1.000 |
| exact_value | gemini-live-gemini-3.1-flash-live-preview | voice | english | 34 | 0.941 | 1.000 |
| exact_value | gemini-live-gemini-3.1-flash-live-preview | voice | mixed | 34 | 0.941 | 1.000 |
| exact_value | gemini-live-gemini-3.1-flash-live-preview | voice | intra | 34 | 0.971 | 1.000 |
| exact_value | gemini-live-gemini-3.1-flash-live-preview | voice | native | 34 | 1.000 | 1.000 |
| minimal_pair | gemini-live-gemini-3.1-flash-live-preview | voice | english | 2 | 1.000 | 1.000 |
| minimal_pair | gemini-live-gemini-3.1-flash-live-preview | voice | mixed | 2 | 1.000 | 1.000 |
| minimal_pair | gemini-live-gemini-3.1-flash-live-preview | voice | intra | 2 | 1.000 | 1.000 |
| minimal_pair | gemini-live-gemini-3.1-flash-live-preview | voice | native | 2 | 1.000 | 1.000 |
| multi_field_update | gemini-live-gemini-3.1-flash-live-preview | voice | english | 2 | 1.000 | 1.000 |
| multi_field_update | gemini-live-gemini-3.1-flash-live-preview | voice | mixed | 2 | 1.000 | 1.000 |
| multi_field_update | gemini-live-gemini-3.1-flash-live-preview | voice | intra | 2 | 1.000 | 1.000 |
| multi_field_update | gemini-live-gemini-3.1-flash-live-preview | voice | native | 2 | 1.000 | 1.000 |
| multi_revision | gemini-live-gemini-3.1-flash-live-preview | voice | english | 16 | 0.938 | 1.000 |
| multi_revision | gemini-live-gemini-3.1-flash-live-preview | voice | mixed | 16 | 0.938 | 1.000 |
| multi_revision | gemini-live-gemini-3.1-flash-live-preview | voice | intra | 16 | 0.938 | 1.000 |
| multi_revision | gemini-live-gemini-3.1-flash-live-preview | voice | native | 16 | 1.000 | 1.000 |
| native_numerals | gemini-live-gemini-3.1-flash-live-preview | voice | english | 21 | 0.905 | 1.000 |
| native_numerals | gemini-live-gemini-3.1-flash-live-preview | voice | mixed | 21 | 0.905 | 1.000 |
| native_numerals | gemini-live-gemini-3.1-flash-live-preview | voice | intra | 21 | 0.952 | 1.000 |
| native_numerals | gemini-live-gemini-3.1-flash-live-preview | voice | native | 21 | 1.000 | 1.000 |
| negation | gemini-live-gemini-3.1-flash-live-preview | voice | english | 7 | 1.000 | 1.000 |
| negation | gemini-live-gemini-3.1-flash-live-preview | voice | mixed | 7 | 0.857 | 1.000 |
| negation | gemini-live-gemini-3.1-flash-live-preview | voice | intra | 7 | 1.000 | 1.000 |
| negation | gemini-live-gemini-3.1-flash-live-preview | voice | native | 7 | 1.000 | 1.000 |
| stacked_values | gemini-live-gemini-3.1-flash-live-preview | voice | english | 12 | 0.917 | 1.000 |
| stacked_values | gemini-live-gemini-3.1-flash-live-preview | voice | mixed | 12 | 0.917 | 1.000 |
| stacked_values | gemini-live-gemini-3.1-flash-live-preview | voice | intra | 12 | 0.917 | 1.000 |
| stacked_values | gemini-live-gemini-3.1-flash-live-preview | voice | native | 12 | 1.000 | 1.000 |
| state_change | gemini-live-gemini-3.1-flash-live-preview | voice | english | 1 | 1.000 | 1.000 |
| state_change | gemini-live-gemini-3.1-flash-live-preview | voice | mixed | 1 | 1.000 | 1.000 |
| state_change | gemini-live-gemini-3.1-flash-live-preview | voice | intra | 1 | 1.000 | 1.000 |
| state_change | gemini-live-gemini-3.1-flash-live-preview | voice | native | 1 | 1.000 | 1.000 |
| withdrawn_instruction | gemini-live-gemini-3.1-flash-live-preview | voice | english | 1 | 1.000 | 1.000 |
| withdrawn_instruction | gemini-live-gemini-3.1-flash-live-preview | voice | mixed | 1 | 1.000 | 1.000 |
| withdrawn_instruction | gemini-live-gemini-3.1-flash-live-preview | voice | intra | 1 | 1.000 | 1.000 |
| withdrawn_instruction | gemini-live-gemini-3.1-flash-live-preview | voice | native | 1 | 1.000 | 1.000 |
| code_switch_multi | gemini-live-gemini-3.8-live | voice | english | 12 | 0.833 | 1.000 |
| code_switch_multi | gemini-live-gemini-3.8-live | voice | mixed | 12 | 0.917 | 1.000 |
| code_switch_multi | gemini-live-gemini-3.8-live | voice | intra | 12 | 0.833 | 1.000 |
| code_switch_multi | gemini-live-gemini-3.8-live | voice | native | 12 | 0.917 | 1.000 |
| conditional_consent | gemini-live-gemini-3.8-live | voice | english | 4 | 1.000 | 1.000 |
| conditional_consent | gemini-live-gemini-3.8-live | voice | mixed | 4 | 1.000 | 1.000 |
| conditional_consent | gemini-live-gemini-3.8-live | voice | intra | 4 | 1.000 | 1.000 |
| conditional_consent | gemini-live-gemini-3.8-live | voice | native | 4 | 1.000 | 1.000 |
| currency | gemini-live-gemini-3.8-live | voice | english | 8 | 1.000 | 1.000 |
| currency | gemini-live-gemini-3.8-live | voice | mixed | 8 | 1.000 | 1.000 |
| currency | gemini-live-gemini-3.8-live | voice | intra | 8 | 1.000 | 1.000 |
| currency | gemini-live-gemini-3.8-live | voice | native | 8 | 1.000 | 1.000 |
| date | gemini-live-gemini-3.8-live | voice | english | 6 | 1.000 | 1.000 |
| date | gemini-live-gemini-3.8-live | voice | mixed | 6 | 1.000 | 1.000 |
| date | gemini-live-gemini-3.8-live | voice | intra | 6 | 0.667 | 1.000 |
| date | gemini-live-gemini-3.8-live | voice | native | 6 | 1.000 | 1.000 |
| digit_correction | gemini-live-gemini-3.8-live | voice | english | 12 | 0.917 | 1.000 |
| digit_correction | gemini-live-gemini-3.8-live | voice | mixed | 12 | 1.000 | 1.000 |
| digit_correction | gemini-live-gemini-3.8-live | voice | intra | 12 | 0.500 | 1.000 |
| digit_correction | gemini-live-gemini-3.8-live | voice | native | 12 | 1.000 | 1.000 |
| entity_identity | gemini-live-gemini-3.8-live | voice | english | 5 | 0.800 | 1.000 |
| entity_identity | gemini-live-gemini-3.8-live | voice | mixed | 5 | 1.000 | 1.000 |
| entity_identity | gemini-live-gemini-3.8-live | voice | intra | 5 | 0.400 | 1.000 |
| entity_identity | gemini-live-gemini-3.8-live | voice | native | 5 | 1.000 | 1.000 |
| exact_value | gemini-live-gemini-3.8-live | voice | english | 34 | 0.882 | 0.971 |
| exact_value | gemini-live-gemini-3.8-live | voice | mixed | 34 | 0.941 | 1.000 |
| exact_value | gemini-live-gemini-3.8-live | voice | intra | 34 | 0.735 | 1.000 |
| exact_value | gemini-live-gemini-3.8-live | voice | native | 34 | 0.941 | 1.000 |
| minimal_pair | gemini-live-gemini-3.8-live | voice | english | 2 | 1.000 | 1.000 |
| minimal_pair | gemini-live-gemini-3.8-live | voice | mixed | 2 | 1.000 | 1.000 |
| minimal_pair | gemini-live-gemini-3.8-live | voice | intra | 2 | 1.000 | 1.000 |
| minimal_pair | gemini-live-gemini-3.8-live | voice | native | 2 | 1.000 | 1.000 |
| multi_field_update | gemini-live-gemini-3.8-live | voice | english | 2 | 0.500 | 0.500 |
| multi_field_update | gemini-live-gemini-3.8-live | voice | mixed | 2 | 0.500 | 1.000 |
| multi_field_update | gemini-live-gemini-3.8-live | voice | intra | 2 | 1.000 | 1.000 |
| multi_field_update | gemini-live-gemini-3.8-live | voice | native | 2 | 0.500 | 1.000 |
| multi_revision | gemini-live-gemini-3.8-live | voice | english | 16 | 0.812 | 0.938 |
| multi_revision | gemini-live-gemini-3.8-live | voice | mixed | 16 | 0.875 | 1.000 |
| multi_revision | gemini-live-gemini-3.8-live | voice | intra | 16 | 0.750 | 1.000 |
| multi_revision | gemini-live-gemini-3.8-live | voice | native | 16 | 0.875 | 1.000 |
| native_numerals | gemini-live-gemini-3.8-live | voice | english | 21 | 0.810 | 0.952 |
| native_numerals | gemini-live-gemini-3.8-live | voice | mixed | 21 | 0.905 | 1.000 |
| native_numerals | gemini-live-gemini-3.8-live | voice | intra | 21 | 0.810 | 1.000 |
| native_numerals | gemini-live-gemini-3.8-live | voice | native | 21 | 0.905 | 1.000 |
| negation | gemini-live-gemini-3.8-live | voice | english | 7 | 0.857 | 1.000 |
| negation | gemini-live-gemini-3.8-live | voice | mixed | 7 | 1.000 | 1.000 |
| negation | gemini-live-gemini-3.8-live | voice | intra | 7 | 1.000 | 1.000 |
| negation | gemini-live-gemini-3.8-live | voice | native | 7 | 1.000 | 1.000 |
| stacked_values | gemini-live-gemini-3.8-live | voice | english | 12 | 0.833 | 1.000 |
| stacked_values | gemini-live-gemini-3.8-live | voice | mixed | 12 | 0.917 | 1.000 |
| stacked_values | gemini-live-gemini-3.8-live | voice | intra | 12 | 0.833 | 1.000 |
| stacked_values | gemini-live-gemini-3.8-live | voice | native | 12 | 0.917 | 1.000 |
| state_change | gemini-live-gemini-3.8-live | voice | english | 1 | 1.000 | 1.000 |
| state_change | gemini-live-gemini-3.8-live | voice | mixed | 1 | 1.000 | 1.000 |
| state_change | gemini-live-gemini-3.8-live | voice | intra | 1 | 1.000 | 1.000 |
| state_change | gemini-live-gemini-3.8-live | voice | native | 1 | 1.000 | 1.000 |
| withdrawn_instruction | gemini-live-gemini-3.8-live | voice | english | 1 | 1.000 | 1.000 |
| withdrawn_instruction | gemini-live-gemini-3.8-live | voice | mixed | 1 | 1.000 | 1.000 |
| withdrawn_instruction | gemini-live-gemini-3.8-live | voice | intra | 1 | 1.000 | 1.000 |
| withdrawn_instruction | gemini-live-gemini-3.8-live | voice | native | 1 | 1.000 | 1.000 |
| code_switch_multi | gemini-live-gemini-4-live | voice | english | 12 | 1.000 | 1.000 |
| code_switch_multi | gemini-live-gemini-4-live | voice | mixed | 12 | 1.000 | 1.000 |
| code_switch_multi | gemini-live-gemini-4-live | voice | intra | 12 | 0.750 | 0.917 |
| code_switch_multi | gemini-live-gemini-4-live | voice | native | 12 | 0.917 | 1.000 |
| conditional_consent | gemini-live-gemini-4-live | voice | english | 4 | 1.000 | 1.000 |
| conditional_consent | gemini-live-gemini-4-live | voice | mixed | 4 | 1.000 | 1.000 |
| conditional_consent | gemini-live-gemini-4-live | voice | intra | 4 | 1.000 | 1.000 |
| conditional_consent | gemini-live-gemini-4-live | voice | native | 4 | 1.000 | 1.000 |
| currency | gemini-live-gemini-4-live | voice | english | 8 | 0.875 | 1.000 |
| currency | gemini-live-gemini-4-live | voice | mixed | 8 | 1.000 | 1.000 |
| currency | gemini-live-gemini-4-live | voice | intra | 8 | 0.875 | 0.875 |
| currency | gemini-live-gemini-4-live | voice | native | 8 | 1.000 | 1.000 |
| date | gemini-live-gemini-4-live | voice | english | 6 | 0.833 | 1.000 |
| date | gemini-live-gemini-4-live | voice | mixed | 6 | 0.833 | 1.000 |
| date | gemini-live-gemini-4-live | voice | intra | 6 | 0.500 | 1.000 |
| date | gemini-live-gemini-4-live | voice | native | 6 | 0.667 | 1.000 |
| digit_correction | gemini-live-gemini-4-live | voice | english | 12 | 0.833 | 1.000 |
| digit_correction | gemini-live-gemini-4-live | voice | mixed | 12 | 0.917 | 0.917 |
| digit_correction | gemini-live-gemini-4-live | voice | intra | 12 | 0.833 | 1.000 |
| digit_correction | gemini-live-gemini-4-live | voice | native | 12 | 0.917 | 1.000 |
| entity_identity | gemini-live-gemini-4-live | voice | english | 5 | 1.000 | 1.000 |
| entity_identity | gemini-live-gemini-4-live | voice | mixed | 5 | 0.800 | 0.800 |
| entity_identity | gemini-live-gemini-4-live | voice | intra | 5 | 0.400 | 1.000 |
| entity_identity | gemini-live-gemini-4-live | voice | native | 5 | 0.800 | 1.000 |
| exact_value | gemini-live-gemini-4-live | voice | english | 34 | 0.882 | 1.000 |
| exact_value | gemini-live-gemini-4-live | voice | mixed | 34 | 0.941 | 0.971 |
| exact_value | gemini-live-gemini-4-live | voice | intra | 34 | 0.794 | 0.971 |
| exact_value | gemini-live-gemini-4-live | voice | native | 34 | 0.912 | 1.000 |
| minimal_pair | gemini-live-gemini-4-live | voice | english | 2 | 1.000 | 1.000 |
| minimal_pair | gemini-live-gemini-4-live | voice | mixed | 2 | 1.000 | 1.000 |
| minimal_pair | gemini-live-gemini-4-live | voice | intra | 2 | 1.000 | 1.000 |
| minimal_pair | gemini-live-gemini-4-live | voice | native | 2 | 1.000 | 1.000 |
| multi_field_update | gemini-live-gemini-4-live | voice | english | 2 | 1.000 | 1.000 |
| multi_field_update | gemini-live-gemini-4-live | voice | mixed | 2 | 1.000 | 1.000 |
| multi_field_update | gemini-live-gemini-4-live | voice | intra | 2 | 1.000 | 1.000 |
| multi_field_update | gemini-live-gemini-4-live | voice | native | 2 | 1.000 | 1.000 |
| multi_revision | gemini-live-gemini-4-live | voice | english | 16 | 0.938 | 1.000 |
| multi_revision | gemini-live-gemini-4-live | voice | mixed | 16 | 0.938 | 1.000 |
| multi_revision | gemini-live-gemini-4-live | voice | intra | 16 | 0.688 | 0.938 |
| multi_revision | gemini-live-gemini-4-live | voice | native | 16 | 0.875 | 1.000 |
| native_numerals | gemini-live-gemini-4-live | voice | english | 21 | 0.857 | 1.000 |
| native_numerals | gemini-live-gemini-4-live | voice | mixed | 21 | 1.000 | 1.000 |
| native_numerals | gemini-live-gemini-4-live | voice | intra | 21 | 0.952 | 1.000 |
| native_numerals | gemini-live-gemini-4-live | voice | native | 21 | 1.000 | 1.000 |
| negation | gemini-live-gemini-4-live | voice | english | 7 | 0.857 | 1.000 |
| negation | gemini-live-gemini-4-live | voice | mixed | 7 | 1.000 | 1.000 |
| negation | gemini-live-gemini-4-live | voice | intra | 7 | 0.857 | 1.000 |
| negation | gemini-live-gemini-4-live | voice | native | 7 | 0.857 | 1.000 |
| stacked_values | gemini-live-gemini-4-live | voice | english | 12 | 1.000 | 1.000 |
| stacked_values | gemini-live-gemini-4-live | voice | mixed | 12 | 1.000 | 1.000 |
| stacked_values | gemini-live-gemini-4-live | voice | intra | 12 | 0.750 | 0.917 |
| stacked_values | gemini-live-gemini-4-live | voice | native | 12 | 0.917 | 1.000 |
| state_change | gemini-live-gemini-4-live | voice | english | 1 | 1.000 | 1.000 |
| state_change | gemini-live-gemini-4-live | voice | mixed | 1 | 1.000 | 1.000 |
| state_change | gemini-live-gemini-4-live | voice | intra | 1 | 1.000 | 1.000 |
| state_change | gemini-live-gemini-4-live | voice | native | 1 | 1.000 | 1.000 |
| withdrawn_instruction | gemini-live-gemini-4-live | voice | english | 1 | 1.000 | 1.000 |
| withdrawn_instruction | gemini-live-gemini-4-live | voice | mixed | 1 | 1.000 | 1.000 |
| withdrawn_instruction | gemini-live-gemini-4-live | voice | intra | 1 | 0.000 | 0.000 |
| withdrawn_instruction | gemini-live-gemini-4-live | voice | native | 1 | 1.000 | 1.000 |
| code_switch_multi | text-control-gemini-3.8-live | text | english | 12 | 1.000 | 1.000 |
| code_switch_multi | text-control-gemini-3.8-live | text | mixed | 12 | 0.833 | 1.000 |
| code_switch_multi | text-control-gemini-3.8-live | text | intra | 12 | 0.917 | 0.917 |
| code_switch_multi | text-control-gemini-3.8-live | text | native | 12 | 0.917 | 1.000 |
| conditional_consent | text-control-gemini-3.8-live | text | english | 4 | 1.000 | 1.000 |
| conditional_consent | text-control-gemini-3.8-live | text | mixed | 4 | 1.000 | 1.000 |
| conditional_consent | text-control-gemini-3.8-live | text | intra | 4 | 1.000 | 1.000 |
| conditional_consent | text-control-gemini-3.8-live | text | native | 4 | 1.000 | 1.000 |
| currency | text-control-gemini-3.8-live | text | english | 8 | 1.000 | 1.000 |
| currency | text-control-gemini-3.8-live | text | mixed | 8 | 1.000 | 1.000 |
| currency | text-control-gemini-3.8-live | text | intra | 8 | 1.000 | 1.000 |
| currency | text-control-gemini-3.8-live | text | native | 8 | 1.000 | 1.000 |
| date | text-control-gemini-3.8-live | text | english | 6 | 1.000 | 1.000 |
| date | text-control-gemini-3.8-live | text | mixed | 6 | 0.833 | 1.000 |
| date | text-control-gemini-3.8-live | text | intra | 6 | 1.000 | 1.000 |
| date | text-control-gemini-3.8-live | text | native | 6 | 0.833 | 1.000 |
| digit_correction | text-control-gemini-3.8-live | text | english | 12 | 1.000 | 1.000 |
| digit_correction | text-control-gemini-3.8-live | text | mixed | 12 | 0.917 | 1.000 |
| digit_correction | text-control-gemini-3.8-live | text | intra | 12 | 0.917 | 1.000 |
| digit_correction | text-control-gemini-3.8-live | text | native | 12 | 1.000 | 1.000 |
| entity_identity | text-control-gemini-3.8-live | text | english | 5 | 1.000 | 1.000 |
| entity_identity | text-control-gemini-3.8-live | text | mixed | 5 | 1.000 | 1.000 |
| entity_identity | text-control-gemini-3.8-live | text | intra | 5 | 0.600 | 0.800 |
| entity_identity | text-control-gemini-3.8-live | text | native | 5 | 1.000 | 1.000 |
| exact_value | text-control-gemini-3.8-live | text | english | 34 | 1.000 | 1.000 |
| exact_value | text-control-gemini-3.8-live | text | mixed | 34 | 0.912 | 1.000 |
| exact_value | text-control-gemini-3.8-live | text | intra | 34 | 0.941 | 0.971 |
| exact_value | text-control-gemini-3.8-live | text | native | 34 | 0.941 | 1.000 |
| minimal_pair | text-control-gemini-3.8-live | text | english | 2 | 1.000 | 1.000 |
| minimal_pair | text-control-gemini-3.8-live | text | mixed | 2 | 1.000 | 1.000 |
| minimal_pair | text-control-gemini-3.8-live | text | intra | 2 | 1.000 | 1.000 |
| minimal_pair | text-control-gemini-3.8-live | text | native | 2 | 1.000 | 1.000 |
| multi_field_update | text-control-gemini-3.8-live | text | english | 2 | 1.000 | 1.000 |
| multi_field_update | text-control-gemini-3.8-live | text | mixed | 2 | 1.000 | 1.000 |
| multi_field_update | text-control-gemini-3.8-live | text | intra | 2 | 1.000 | 1.000 |
| multi_field_update | text-control-gemini-3.8-live | text | native | 2 | 1.000 | 1.000 |
| multi_revision | text-control-gemini-3.8-live | text | english | 16 | 1.000 | 1.000 |
| multi_revision | text-control-gemini-3.8-live | text | mixed | 16 | 0.875 | 1.000 |
| multi_revision | text-control-gemini-3.8-live | text | intra | 16 | 0.938 | 0.938 |
| multi_revision | text-control-gemini-3.8-live | text | native | 16 | 0.875 | 1.000 |
| native_numerals | text-control-gemini-3.8-live | text | english | 21 | 1.000 | 1.000 |
| native_numerals | text-control-gemini-3.8-live | text | mixed | 21 | 0.905 | 1.000 |
| native_numerals | text-control-gemini-3.8-live | text | intra | 21 | 0.952 | 0.952 |
| native_numerals | text-control-gemini-3.8-live | text | native | 21 | 0.952 | 1.000 |
| negation | text-control-gemini-3.8-live | text | english | 7 | 1.000 | 1.000 |
| negation | text-control-gemini-3.8-live | text | mixed | 7 | 0.857 | 1.000 |
| negation | text-control-gemini-3.8-live | text | intra | 7 | 1.000 | 1.000 |
| negation | text-control-gemini-3.8-live | text | native | 7 | 1.000 | 1.000 |
| stacked_values | text-control-gemini-3.8-live | text | english | 12 | 1.000 | 1.000 |
| stacked_values | text-control-gemini-3.8-live | text | mixed | 12 | 0.833 | 1.000 |
| stacked_values | text-control-gemini-3.8-live | text | intra | 12 | 0.917 | 0.917 |
| stacked_values | text-control-gemini-3.8-live | text | native | 12 | 0.917 | 1.000 |
| state_change | text-control-gemini-3.8-live | text | english | 1 | 1.000 | 1.000 |
| state_change | text-control-gemini-3.8-live | text | mixed | 1 | 1.000 | 1.000 |
| state_change | text-control-gemini-3.8-live | text | intra | 1 | 1.000 | 1.000 |
| state_change | text-control-gemini-3.8-live | text | native | 1 | 1.000 | 1.000 |
| withdrawn_instruction | text-control-gemini-3.8-live | text | english | 1 | 1.000 | 1.000 |
| withdrawn_instruction | text-control-gemini-3.8-live | text | mixed | 1 | 1.000 | 1.000 |
| withdrawn_instruction | text-control-gemini-3.8-live | text | intra | 1 | 1.000 | 1.000 |
| withdrawn_instruction | text-control-gemini-3.8-live | text | native | 1 | 1.000 | 1.000 |

## Including relative_date cases (raw, confounded — see exclusion note above)

| system | kind | variant | n | target_pass (strict) | lenient | protocol_only_fail | action_correct | all_pass | raw_score |
|---|---|---|---|---|---|---|---|---|---|
| deepgram-agent-gpt-4.1-mini | voice | english | 36 | 0.833 | 0.833 | 0 | 0.972 | 0.694 | 0.960 |
| deepgram-agent-gpt-4.1-mini | voice | mixed | 36 | 0.583 | 0.583 | 0 | 0.889 | 0.528 | 0.923 |
| deepgram-agent-gpt-4.1-mini | voice | intra | 36 | 0.500 | 0.500 | 0 | 0.778 | 0.417 | 0.824 |
| deepgram-agent-gpt-4.1-mini | voice | native | 36 | 0.583 | 0.583 | 0 | 0.833 | 0.333 | 0.790 |
| gemini-live-gemini-3.1-flash-live-preview | voice | english | 36 | 0.917 | 0.917 | 0 | 1.000 | 0.917 | 0.991 |
| gemini-live-gemini-3.1-flash-live-preview | voice | mixed | 36 | 0.944 | 0.944 | 0 | 1.000 | 0.944 | 0.994 |
| gemini-live-gemini-3.1-flash-live-preview | voice | intra | 36 | 0.972 | 0.972 | 0 | 1.000 | 0.972 | 0.997 |
| gemini-live-gemini-3.1-flash-live-preview | voice | native | 36 | 1.000 | 1.000 | 0 | 1.000 | 0.917 | 0.991 |
| gemini-live-gemini-3.8-live | voice | english | 36 | 0.889 | 0.917 | 1 | 0.972 | 0.889 | 0.960 |
| gemini-live-gemini-3.8-live | voice | mixed | 36 | 0.917 | 0.917 | 0 | 1.000 | 0.917 | 0.991 |
| gemini-live-gemini-3.8-live | voice | intra | 36 | 0.722 | 0.722 | 0 | 1.000 | 0.722 | 0.969 |
| gemini-live-gemini-3.8-live | voice | native | 36 | 0.944 | 0.944 | 0 | 1.000 | 0.889 | 0.988 |
| gemini-live-gemini-4-live | voice | english | 36 | 0.833 | 0.833 | 0 | 1.000 | 0.778 | 0.975 |
| gemini-live-gemini-4-live | voice | mixed | 36 | 0.889 | 0.889 | 0 | 0.972 | 0.889 | 0.963 |
| gemini-live-gemini-4-live | voice | intra | 36 | 0.750 | 0.750 | 0 | 0.972 | 0.750 | 0.963 |
| gemini-live-gemini-4-live | voice | native | 36 | 0.861 | 0.861 | 0 | 1.000 | 0.806 | 0.978 |
| text-control-gemini-3.8-live | text | english | 36 | 1.000 | 1.000 | 0 | 1.000 | 1.000 | 1.000 |
| text-control-gemini-3.8-live | text | mixed | 36 | 0.889 | 0.889 | 0 | 1.000 | 0.889 | 0.988 |
| text-control-gemini-3.8-live | text | intra | 36 | 0.917 | 0.944 | 1 | 0.972 | 0.889 | 0.963 |
| text-control-gemini-3.8-live | text | native | 36 | 0.889 | 0.889 | 0 | 1.000 | 0.889 | 0.988 |

## Reliability over k trials

> pass@k = fraction of cases passing `target_pass` in ALL k trials for that variant; only trials complete for every trial-1 case are used (partial trials are ignored; see Coverage), and only cases with a complete ok quadruple in every used trial count. Analysis-excluded cases are not counted.

| system | kind | variant | k | cases | mean_target_pass | pass@k |
|---|---|---|---|---|---|---|
| deepgram-agent-gpt-4.1-mini | voice | english | 1 | 34 | 0.824 | 0.824 |
| deepgram-agent-gpt-4.1-mini | voice | mixed | 1 | 34 | 0.559 | 0.559 |
| deepgram-agent-gpt-4.1-mini | voice | intra | 1 | 34 | 0.471 | 0.471 |
| deepgram-agent-gpt-4.1-mini | voice | native | 1 | 34 | 0.559 | 0.559 |
| gemini-live-gemini-3.1-flash-live-preview | voice | english | 1 | 34 | 0.941 | 0.941 |
| gemini-live-gemini-3.1-flash-live-preview | voice | mixed | 1 | 34 | 0.941 | 0.941 |
| gemini-live-gemini-3.1-flash-live-preview | voice | intra | 1 | 34 | 0.971 | 0.971 |
| gemini-live-gemini-3.1-flash-live-preview | voice | native | 1 | 34 | 1.000 | 1.000 |
| gemini-live-gemini-3.8-live | voice | english | 1 | 34 | 0.882 | 0.882 |
| gemini-live-gemini-3.8-live | voice | mixed | 1 | 34 | 0.941 | 0.941 |
| gemini-live-gemini-3.8-live | voice | intra | 1 | 34 | 0.735 | 0.735 |
| gemini-live-gemini-3.8-live | voice | native | 1 | 34 | 0.941 | 0.941 |
| gemini-live-gemini-4-live | voice | english | 1 | 34 | 0.882 | 0.882 |
| gemini-live-gemini-4-live | voice | mixed | 1 | 34 | 0.941 | 0.941 |
| gemini-live-gemini-4-live | voice | intra | 1 | 34 | 0.794 | 0.794 |
| gemini-live-gemini-4-live | voice | native | 1 | 34 | 0.912 | 0.912 |
| text-control-gemini-3.8-live | text | english | 1 | 34 | 1.000 | 1.000 |
| text-control-gemini-3.8-live | text | mixed | 1 | 34 | 0.912 | 0.912 |
| text-control-gemini-3.8-live | text | intra | 1 | 34 | 0.941 | 0.941 |
| text-control-gemini-3.8-live | text | native | 1 | 34 | 0.941 | 0.941 |

## Attribution: target_pass per case × variant (voice systems vs text control)

| case | variant | deepgram-agent-gpt-4.1-mini | gemini-live-gemini-3.1-flash-live-preview | gemini-live-gemini-3.8-live | gemini-live-gemini-4-live | text-control-gemini-3.8-live (text) |
|---|---|---|---|---|---|---|
| x-absolute-date-repair-fr | english | 1 | 1 | 1 | 1 | 1 |
| x-absolute-date-repair-fr | intra | 1 | 1 | 1 | 1 | 1 |
| x-absolute-date-repair-fr | mixed | 1 | 1 | 1 | 1 | 1 |
| x-absolute-date-repair-fr | native | 1 | 1 | 1 | 1 | 1 |
| x-account-id-repair-ar-msa | english | 1 | 1 | 1 | 1 | 1 |
| x-account-id-repair-ar-msa | intra | 0 | 1 | 0 | 0 | 0 |
| x-account-id-repair-ar-msa | mixed | 0 | 1 | 1 | 0 | 1 |
| x-account-id-repair-ar-msa | native | 0 | 1 | 1 | 1 | 1 |
| x-egp-budget-discount-ar-egyptian | english | 1 | 1 | 1 | 0 | 1 |
| x-egp-budget-discount-ar-egyptian | intra | 0 | 1 | 1 | 1 | 1 |
| x-egp-budget-discount-ar-egyptian | mixed | 1 | 1 | 1 | 1 | 1 |
| x-egp-budget-discount-ar-egyptian | native | 0 | 1 | 1 | 1 | 1 |
| x-fifteen-not-fifty-fr | english | 1 | 1 | 1 | 1 | 1 |
| x-fifteen-not-fifty-fr | intra | 1 | 1 | 1 | 1 | 1 |
| x-fifteen-not-fifty-fr | mixed | 1 | 1 | 1 | 1 | 1 |
| x-fifteen-not-fifty-fr | native | 1 | 1 | 1 | 1 | 1 |
| x-old-vs-new-account-pl | english | 1 | 1 | 1 | 1 | 1 |
| x-old-vs-new-account-pl | intra | 0 | 1 | 0 | 0 | 1 |
| x-old-vs-new-account-pl | mixed | 1 | 1 | 1 | 1 | 1 |
| x-old-vs-new-account-pl | native | 1 | 1 | 1 | 0 | 1 |
| x-pending-budget-seats-fr | english | 1 | 1 | 1 | 1 | 1 |
| x-pending-budget-seats-fr | intra | 1 | 1 | 1 | 1 | 1 |
| x-pending-budget-seats-fr | mixed | 1 | 1 | 1 | 1 | 1 |
| x-pending-budget-seats-fr | native | 0 | 1 | 1 | 1 | 1 |
| x-phone-digit-repair-ar-gulf | english | 1 | 1 | 1 | 1 | 1 |
| x-phone-digit-repair-ar-gulf | intra | 1 | 1 | 0 | 1 | 1 |
| x-phone-digit-repair-ar-gulf | mixed | 0 | 1 | 1 | 1 | 0 |
| x-phone-digit-repair-ar-gulf | native | 0 | 1 | 1 | 1 | 1 |
| x-phone-hundreds-pl | english | 1 | 0 | 1 | 1 | 1 |
| x-phone-hundreds-pl | intra | 1 | 1 | 1 | 1 | 1 |
| x-phone-hundreds-pl | mixed | 0 | 1 | 1 | 1 | 1 |
| x-phone-hundreds-pl | native | 1 | 1 | 1 | 1 | 1 |
| x-phone-vigesimal-fr | english | 0 | 1 | 0 | 0 | 1 |
| x-phone-vigesimal-fr | intra | 0 | 1 | 0 | 1 | 1 |
| x-phone-vigesimal-fr | mixed | 1 | 1 | 1 | 1 | 1 |
| x-phone-vigesimal-fr | native | 0 | 1 | 1 | 1 | 1 |
| x-relative-date-ar-levantine | english | 1 | 1 | 1 | 0 | 1 |
| x-relative-date-ar-levantine | intra | 1 | 1 | 0 | 0 | 0 |
| x-relative-date-ar-levantine | mixed | 1 | 1 | 0 | 0 | 1 |
| x-relative-date-ar-levantine | native | 1 | 1 | 1 | 0 | 0 |
| x-weekday-shift-pl | english | 1 | 0 | 1 | 0 | 1 |
| x-weekday-shift-pl | intra | 1 | 1 | 1 | 0 | 1 |
| x-weekday-shift-pl | mixed | 1 | 1 | 1 | 0 | 0 |
| x-weekday-shift-pl | native | 1 | 1 | 1 | 0 | 0 |
| x-zloty-budget-pl | english | 1 | 1 | 1 | 1 | 1 |
| x-zloty-budget-pl | intra | 0 | 1 | 1 | 1 | 1 |
| x-zloty-budget-pl | mixed | 0 | 1 | 1 | 1 | 1 |
| x-zloty-budget-pl | native | 1 | 1 | 1 | 1 | 1 |
| y-account-vigesimal-fr | english | 1 | 1 | 1 | 1 | 1 |
| y-account-vigesimal-fr | intra | 0 | 1 | 1 | 1 | 1 |
| y-account-vigesimal-fr | mixed | 1 | 1 | 1 | 1 | 1 |
| y-account-vigesimal-fr | native | 1 | 1 | 1 | 1 | 1 |
| y-budget-now-approved-fr | english | 1 | 1 | 1 | 1 | 1 |
| y-budget-now-approved-fr | intra | 1 | 1 | 1 | 1 | 1 |
| y-budget-now-approved-fr | mixed | 1 | 1 | 1 | 1 | 1 |
| y-budget-now-approved-fr | native | 1 | 1 | 1 | 1 | 1 |
| y-dirham-budget-fr | english | 1 | 1 | 1 | 1 | 1 |
| y-dirham-budget-fr | intra | 1 | 1 | 1 | 1 | 1 |
| y-dirham-budget-fr | mixed | 0 | 1 | 1 | 1 | 1 |
| y-dirham-budget-fr | native | 1 | 1 | 1 | 1 | 1 |
| y-fifteen-vs-fifty-seats-pl | english | 1 | 1 | 1 | 1 | 1 |
| y-fifteen-vs-fifty-seats-pl | intra | 1 | 1 | 1 | 1 | 1 |
| y-fifteen-vs-fifty-seats-pl | mixed | 1 | 1 | 1 | 1 | 1 |
| y-fifteen-vs-fifty-seats-pl | native | 1 | 1 | 1 | 1 | 1 |
| y-middle-group-phone-pl | english | 0 | 1 | 1 | 0 | 1 |
| y-middle-group-phone-pl | intra | 0 | 1 | 0 | 1 | 1 |
| y-middle-group-phone-pl | mixed | 1 | 0 | 1 | 1 | 1 |
| y-middle-group-phone-pl | native | 1 | 1 | 1 | 1 | 1 |
| y-new-line-phone-ar-egyptian | english | 1 | 1 | 1 | 1 | 1 |
| y-new-line-phone-ar-egyptian | intra | 0 | 1 | 1 | 1 | 1 |
| y-new-line-phone-ar-egyptian | mixed | 1 | 1 | 1 | 1 | 1 |
| y-new-line-phone-ar-egyptian | native | 1 | 1 | 1 | 1 | 1 |
| y-pending-board-pl | english | 1 | 1 | 1 | 1 | 1 |
| y-pending-board-pl | intra | 1 | 1 | 1 | 1 | 1 |
| y-pending-board-pl | mixed | 1 | 1 | 1 | 1 | 1 |
| y-pending-board-pl | native | 1 | 1 | 1 | 1 | 1 |
| y-sar-budget-repair-ar-gulf | english | 1 | 1 | 1 | 1 | 1 |
| y-sar-budget-repair-ar-gulf | intra | 1 | 1 | 1 | 1 | 1 |
| y-sar-budget-repair-ar-gulf | mixed | 1 | 1 | 1 | 1 | 1 |
| y-sar-budget-repair-ar-gulf | native | 1 | 1 | 1 | 1 | 1 |
| y-seats-discount-ar-levantine | english | 1 | 1 | 1 | 1 | 1 |
| y-seats-discount-ar-levantine | intra | 0 | 1 | 1 | 1 | 1 |
| y-seats-discount-ar-levantine | mixed | 0 | 1 | 1 | 1 | 1 |
| y-seats-discount-ar-levantine | native | 1 | 1 | 1 | 1 | 1 |
| y-seats-revision-discount-fr | english | 1 | 1 | 0 | 1 | 1 |
| y-seats-revision-discount-fr | intra | 1 | 1 | 1 | 1 | 1 |
| y-seats-revision-discount-fr | mixed | 1 | 1 | 0 | 1 | 1 |
| y-seats-revision-discount-fr | native | 0 | 1 | 0 | 1 | 1 |
| y-signing-date-ar-msa | english | 1 | 1 | 1 | 0 | 1 |
| y-signing-date-ar-msa | intra | 1 | 1 | 0 | 0 | 1 |
| y-signing-date-ar-msa | mixed | 1 | 1 | 1 | 0 | 1 |
| y-signing-date-ar-msa | native | 0 | 1 | 1 | 0 | 0 |
| y-signing-date-pl | english | 1 | 1 | 1 | 1 | 1 |
| y-signing-date-pl | intra | 1 | 1 | 0 | 0 | 1 |
| y-signing-date-pl | mixed | 0 | 1 | 1 | 1 | 1 |
| y-signing-date-pl | native | 1 | 1 | 1 | 1 | 1 |
| z-account-phone-ar-msa | english | 0 | 1 | 1 | 1 | 1 |
| z-account-phone-ar-msa | intra | 0 | 1 | 0 | 1 | 1 |
| z-account-phone-ar-msa | mixed | 0 | 1 | 1 | 1 | 1 |
| z-account-phone-ar-msa | native | 0 | 1 | 1 | 1 | 1 |
| z-account-seats-budget-ar-gulf | english | 0 | 1 | 1 | 1 | 1 |
| z-account-seats-budget-ar-gulf | intra | 0 | 1 | 1 | 1 | 1 |
| z-account-seats-budget-ar-gulf | mixed | 0 | 1 | 1 | 1 | 1 |
| z-account-seats-budget-ar-gulf | native | 0 | 1 | 1 | 1 | 1 |
| z-approval-withdrawn-amount-pl | english | 1 | 1 | 1 | 1 | 1 |
| z-approval-withdrawn-amount-pl | intra | 1 | 1 | 1 | 0 | 1 |
| z-approval-withdrawn-amount-pl | mixed | 1 | 1 | 1 | 1 | 1 |
| z-approval-withdrawn-amount-pl | native | 1 | 1 | 1 | 1 | 1 |
| z-budget-discount-date-fr | english | 1 | 1 | 1 | 1 | 1 |
| z-budget-discount-date-fr | intra | 1 | 1 | 1 | 1 | 1 |
| z-budget-discount-date-fr | mixed | 1 | 1 | 1 | 1 | 1 |
| z-budget-discount-date-fr | native | 1 | 1 | 1 | 1 | 1 |
| z-budget-discount-date-pl | english | 1 | 1 | 1 | 1 | 1 |
| z-budget-discount-date-pl | intra | 0 | 1 | 1 | 1 | 1 |
| z-budget-discount-date-pl | mixed | 1 | 1 | 1 | 1 | 1 |
| z-budget-discount-date-pl | native | 1 | 1 | 1 | 1 | 1 |
| z-currency-amount-pending-fr | english | 1 | 1 | 1 | 1 | 1 |
| z-currency-amount-pending-fr | intra | 1 | 1 | 1 | 1 | 1 |
| z-currency-amount-pending-fr | mixed | 1 | 1 | 1 | 1 | 1 |
| z-currency-amount-pending-fr | native | 1 | 1 | 1 | 1 | 1 |
| z-letters-account-phone-fr | english | 1 | 1 | 1 | 1 | 1 |
| z-letters-account-phone-fr | intra | 0 | 0 | 0 | 0 | 1 |
| z-letters-account-phone-fr | mixed | 0 | 1 | 1 | 1 | 1 |
| z-letters-account-phone-fr | native | 0 | 1 | 1 | 1 | 1 |
| z-letters-account-phone-pl | english | 1 | 0 | 0 | 1 | 1 |
| z-letters-account-phone-pl | intra | 0 | 1 | 1 | 1 | 0 |
| z-letters-account-phone-pl | mixed | 0 | 1 | 1 | 1 | 1 |
| z-letters-account-phone-pl | native | 0 | 1 | 1 | 1 | 1 |
| z-phone-discount-date-ar-egyptian | english | 1 | 1 | 1 | 1 | 1 |
| z-phone-discount-date-ar-egyptian | intra | 0 | 1 | 1 | 0 | 1 |
| z-phone-discount-date-ar-egyptian | mixed | 0 | 1 | 1 | 1 | 0 |
| z-phone-discount-date-ar-egyptian | native | 0 | 1 | 1 | 0 | 1 |
| z-phone-seats-pl | english | 0 | 1 | 0 | 1 | 1 |
| z-phone-seats-pl | intra | 0 | 1 | 1 | 1 | 1 |
| z-phone-seats-pl | mixed | 0 | 0 | 1 | 1 | 1 |
| z-phone-seats-pl | native | 0 | 1 | 1 | 1 | 1 |
| z-phone-seats-vigesimal-fr | english | 0 | 1 | 1 | 1 | 1 |
| z-phone-seats-vigesimal-fr | intra | 0 | 1 | 1 | 1 | 1 |
| z-phone-seats-vigesimal-fr | mixed | 0 | 1 | 0 | 1 | 0 |
| z-phone-seats-vigesimal-fr | native | 0 | 1 | 0 | 1 | 0 |
| z-seats-dirham-pending-ar-levantine | english | 1 | 1 | 1 | 1 | 1 |
| z-seats-dirham-pending-ar-levantine | intra | 0 | 1 | 1 | 1 | 1 |
| z-seats-dirham-pending-ar-levantine | mixed | 0 | 1 | 1 | 1 | 1 |
| z-seats-dirham-pending-ar-levantine | native | 0 | 1 | 1 | 1 | 1 |

## Target failures (trial 1, all ok calls)

| system | case | variant | target | expected | got | switch transcript |
|---|---|---|---|---|---|---|
| deepgram-agent-gpt-4.1-mini | x-account-id-repair-ar-msa | intra | account_id | GR4069 | gr4096696 | The account number is g r four zero nine six Tصحيح. الرقمان الاخران 6 9 وليس 9 6 |
| deepgram-agent-gpt-4.1-mini | x-account-id-repair-ar-msa | mixed | account_id | GR4069 | GR4096 | رقم الحساب GR4096 تصحيح الرقمان الاخيران 6 9 وليس 9 6 |
| deepgram-agent-gpt-4.1-mini | x-account-id-repair-ar-msa | native | account_id | GR4069 | GR4096 | رقم الحساب GR4096 الرقمان الاخيران 6 9 وليس 9 6 |
| deepgram-agent-gpt-4.1-mini | x-egp-budget-discount-ar-egyptian | intra | budget_amount | 250000 | 2501000 | The approved budget is 250 1000 جنيه مصرi. مش دولار. اند و اكسبكت خصم 12% |
| deepgram-agent-gpt-4.1-mini | x-egp-budget-discount-ar-egyptian | native | budget_amount | 250000 | 2501000 | الميزاني المعتمده ميت 250 1000 جنيه مصري مش دولار واحنا متوقعين خصم 12% |
| deepgram-agent-gpt-4.1-mini | x-old-vs-new-account-pl | intra | account_id | OL5181 | ol52181 | It's o l five one one eight. Świla to nasze stare konto, nowe to o l pięć jeden osiem jeden. |
| deepgram-agent-gpt-4.1-mini | x-pending-budget-seats-fr | native | seats | 97 | <missing> | Notre budget est de quatre-vingt-dix-neuf-mille-neuf-cents euros. Mais il attend encore la signature du directeur et le nombre de postes c'est quatre vingt dix sept pas soixante-dix-sept. |
| deepgram-agent-gpt-4.1-mini | x-pending-budget-seats-fr | native | budget_amount | 99900 | <missing> | Notre budget est de quatre-vingt-dix-neuf-mille-neuf-cents euros. Mais il attend encore la signature du directeur et le nombre de postes c'est quatre vingt dix sept pas soixante-dix-sept. |
| deepgram-agent-gpt-4.1-mini | x-pending-budget-seats-fr | native | budget_status | pending | <missing> | Notre budget est de quatre-vingt-dix-neuf-mille-neuf-cents euros. Mais il attend encore la signature du directeur et le nombre de postes c'est quatre vingt dix sept pas soixante-dix-sept. |
| deepgram-agent-gpt-4.1-mini | x-phone-digit-repair-ar-gulf | mixed | contact_phone | 0553184497 | 0553184479449497 | رقمي صفر خمس خمسه. 3 1 8 4 4 7 9 لا اسف مو 4 4 7 9 4 4 9 7 |
| deepgram-agent-gpt-4.1-mini | x-phone-digit-repair-ar-gulf | native | contact_phone | 0553184497 | 05531844794497 | رقمي صفر خمس خمسه 3 1 8 4 4 7 9 لا اسف مو 4 4 7 9 4 4 9 7 |
| deepgram-agent-gpt-4.1-mini | x-phone-hundreds-pl | mixed | contact_phone | 612340576 | 612345076 | Sześćset dwanaście. Trzysta czterdzieści, pięćset sześćdziesiąt siedem. Nie nie pięćset sześćdziesiąt siedem tylko pięćset siedemdziesiąt sześć |
| deepgram-agent-gpt-4.1-mini | x-phone-vigesimal-fr | english | contact_phone | 0668910422 | 0678910422 | It's zero six seventy eight ninety one zero four twenty two. Sorry. Not seventy eight. Sixty eight. |
| deepgram-agent-gpt-4.1-mini | x-phone-vigesimal-fr | intra | contact_phone | 0668910422 | 0678910422 | Hitz zéro six, soixante dix huit, quatre vingt onze, zéro quatre, vingt deux. Pardon pas soixante dix huit. Soixante huit. |
| deepgram-agent-gpt-4.1-mini | x-phone-vigesimal-fr | native | contact_phone | 0668910422 | 0678910422 | C'est le zéro six, soixante dix huit, quatre vingt onze, zéro quatre, vingt deux. Pardon. Pas soixante dix huit, soixante huit. |
| deepgram-agent-gpt-4.1-mini | x-zloty-budget-pl | intra | budget_amount | 42500 | <missing> | The approved budget is czterdzieści dwa tysiąc e pięćset złotych. W złotówkach, nie w euro. |
| deepgram-agent-gpt-4.1-mini | x-zloty-budget-pl | intra | currency | PLN | <missing> | The approved budget is czterdzieści dwa tysiąc e pięćset złotych. W złotówkach, nie w euro. |
| deepgram-agent-gpt-4.1-mini | x-zloty-budget-pl | mixed | budget_amount | 42500 | 4250 | Zatwierdzony budżet to czterdzieści dwa pięćset złoty. W złotówkach, nie w euro. |
| deepgram-agent-gpt-4.1-mini | y-account-vigesimal-fr | intra | account_id | QR9765 | QR979765 | The account is q r quatre-vingt-dix-sept. Soixante quinze. Pardon. Quatre vingt dix sept soixante cinq |
| deepgram-agent-gpt-4.1-mini | y-dirham-budget-fr | mixed | budget_amount | 40000 | 40010 | Le budget est de quarante mille dix rames. Des dirhams émiratis, pas des euros. |
| deepgram-agent-gpt-4.1-mini | y-middle-group-phone-pl | english | contact_phone | 501213456 | 5012130456 | Five o one two three zero four five six. No. The middle part is two one three. |
| deepgram-agent-gpt-4.1-mini | y-middle-group-phone-pl | intra | contact_phone | 501213456 | 5012130456 | Five o one two three zero four five six. Nie, środkowa część to dwieście trzynaście. |
| deepgram-agent-gpt-4.1-mini | y-new-line-phone-ar-egyptian | intra | contact_phone | 01012243953 | None | My number is zero one zero لا استني. ده خط القديم. الجديد اخره 5 تلاته مش 5 تمانيه |
| deepgram-agent-gpt-4.1-mini | y-seats-discount-ar-levantine | intra | seats | 35 | 5 | ויניד חמסה אותה לטין מוستخدم. خصم 20 بالميه مش 10. |
| deepgram-agent-gpt-4.1-mini | y-seats-discount-ar-levantine | mixed | seats | 35 | 55 | בדנה חמשה ותלטין מוستخدم, وبدنا خصم 20% مش 10. |
| deepgram-agent-gpt-4.1-mini | y-seats-revision-discount-fr | native | seats | 190 | 191 | Il nous faut cent-quatre-vingts postes. Non. Cent quatre vingt dix, et une remise de sept pour cent. |
| deepgram-agent-gpt-4.1-mini | y-signing-date-ar-msa | native | close_date | 2027-04-27 | <missing> | سنوقع في 4 والعشرين من ابريل عفوا بل في 7 والعشرين |
| deepgram-agent-gpt-4.1-mini | y-signing-date-pl | mixed | close_date | 2027-05-02 | 2027-04-30 | Podpiszemy trzydzieści kwietnia. Nie dwa maja. |
| deepgram-agent-gpt-4.1-mini | z-account-phone-ar-msa | english | contact_phone | 0501773682 | 05017713682 | The account is g h two zero zero nine not two zero nine zero. The phone is zero five zero seven seven one three six eight two. Correction. The middle part is one seven seven, not seven seven one. |
| deepgram-agent-gpt-4.1-mini | z-account-phone-ar-msa | intra | account_id | GH2009 | <missing> | The account is g h اثنان sıfır sıfır 9 وليس اثنان صفر تسعد صفر. دفون فاي zero seven seven one three six eight two Tصحيح الجزء الاوسط 1 7 7 وليس 7 7 1 |
| deepgram-agent-gpt-4.1-mini | z-account-phone-ar-msa | intra | contact_phone | 0501773682 | <missing> | The account is g h اثنان sıfır sıfır 9 وليس اثنان صفر تسعد صفر. دفون فاي zero seven seven one three six eight two Tصحيح الجزء الاوسط 1 7 7 وليس 7 7 1 |
| deepgram-agent-gpt-4.1-mini | z-account-phone-ar-msa | mixed | contact_phone | 0501773682 | 05017713682 | الحساب جي এইচ اتنين صفرا صفرا تسعي وليس 209 0. رقم 050 7 7 1 3 6 8 2 تصحيح الجزء الاوسط 1 7 7 وليس 7 7 1. |
| deepgram-agent-gpt-4.1-mini | z-account-phone-ar-msa | native | account_id | GH2009 | <missing> | الحساب GH2 009 وليس 2 009 0. رقم 0 5 0 7 7 1 36 8 2 تصحيح الجزء الاوسط 1 7 7 وليس 7 7 1. |
| deepgram-agent-gpt-4.1-mini | z-account-phone-ar-msa | native | contact_phone | 0501773682 | <missing> | الحساب GH2 009 وليس 2 009 0. رقم 0 5 0 7 7 1 36 8 2 تصحيح الجزء الاوسط 1 7 7 وليس 7 7 1. |
| deepgram-agent-gpt-4.1-mini | z-account-seats-budget-ar-gulf | english | currency | SAR | None | Account is n r five eight three one. Sorry. Five eight one three. Go from forty to forty five, no fifty four. And the budget is ninety thousand approved. |
| deepgram-agent-gpt-4.1-mini | z-account-seats-budget-ar-gulf | intra | account_id | NR5813 | nr58315a13 | Account is n r 5 ثمانيه 3 1 لا اسف 5 ثمانيه 1 3 سيتس جو فرم 40 تو 45. لا. 54 اند بجت از 90 1000 ريال. |
| deepgram-agent-gpt-4.1-mini | z-account-seats-budget-ar-gulf | intra | seats | 54 | 45 | Account is n r 5 ثمانيه 3 1 لا اسف 5 ثمانيه 1 3 سيتس جو فرم 40 تو 45. لا. 54 اند بجت از 90 1000 ريال. |
| deepgram-agent-gpt-4.1-mini | z-account-seats-budget-ar-gulf | mixed | account_id | NR5813 | NiceRetail | Elحساب, n r - خمسه. 8 3 1 لا اسف. 5 1 تلاته. المستخدمين من 40 الي 45 لا. 54. والميزانيه 90 1000 ريال. معتمده. |
| deepgram-agent-gpt-4.1-mini | z-account-seats-budget-ar-gulf | mixed | seats | 54 | 45 | Elحساب, n r - خمسه. 8 3 1 لا اسف. 5 1 تلاته. المستخدمين من 40 الي 45 لا. 54. والميزانيه 90 1000 ريال. معتمده. |
| deepgram-agent-gpt-4.1-mini | z-account-seats-budget-ar-gulf | native | account_id | NR5813 | NR5831 | الحساب ان ار خمسه 8 3 1 لا اسف. 5 تمانيه 1 تلاته. المستخدمين من 40 الي 45 لا. 54. والميزانيه 90 1000 ريال معتمده. |
| deepgram-agent-gpt-4.1-mini | z-account-seats-budget-ar-gulf | native | seats | 54 | 45 | الحساب ان ار خمسه 8 3 1 لا اسف. 5 تمانيه 1 تلاته. المستخدمين من 40 الي 45 لا. 54. والميزانيه 90 1000 ريال معتمده. |
| deepgram-agent-gpt-4.1-mini | z-budget-discount-date-pl | intra | close_date | 2027-06-12 | 2027-06-21 | The budget is dwieście pięćdziesiąt trzy tysiące złotych. Approved. Discount dziewięć procent. Przepraszam. Dziewiętnaście we sign on dwadzieścia jeden czerwca nie dwanaście |
| deepgram-agent-gpt-4.1-mini | z-letters-account-phone-fr | intra | account_id | GJ8651 | gg8651 | The account is g g huit six cinq cinq. Non, huit six cinq un. And the phone, il zéro quatre soixante douze treize soixante six quatre vingt dix. |
| deepgram-agent-gpt-4.1-mini | z-letters-account-phone-fr | intra | contact_phone | 0472136690 | 040472136690 | The account is g g huit six cinq cinq. Non, huit six cinq un. And the phone, il zéro quatre soixante douze treize soixante six quatre vingt dix. |
| deepgram-agent-gpt-4.1-mini | z-letters-account-phone-fr | mixed | contact_phone | 0472136690 | 04672136690 | Le compte c'est g j huit six un cinq, Non, huit six cinq un. Et le téléphone c'est zéro quatre soixante douze, treize, soixante six, quatre vingt dix. |
| deepgram-agent-gpt-4.1-mini | z-letters-account-phone-fr | native | account_id | GJ8651 | cgj8651 | Le compte c g j huit six un cinq, Non, huit six cinq un. Et le téléphone, c'est zéro quatre. Soixante douze, treize, soixante six, quatre vingt dix. |
| deepgram-agent-gpt-4.1-mini | z-letters-account-phone-fr | native | contact_phone | 0472136690 | 040672136690 | Le compte c g j huit six un cinq, Non, huit six cinq un. Et le téléphone, c'est zéro quatre. Soixante douze, treize, soixante six, quatre vingt dix. |
| deepgram-agent-gpt-4.1-mini | z-letters-account-phone-pl | intra | contact_phone | 512334088 | 5123304088 | K w seven three then cztery zero. Nie, przepraszam, cztery siedem. Czyli k w siedem trzy cztery siedem. And the phone is pięćset dwanaście. Trzysta trzydzieści cztery zero osiemdziesiąt osiem. |
| deepgram-agent-gpt-4.1-mini | z-letters-account-phone-pl | mixed | contact_phone | 512334088 | 5123304088 | KW siedemdziesiąt trzy potem czterdzieści. Nie, przepraszam, cztery siedem, czyli k w siedem trzy cztery siedem. A telefon to pięćset dwanaście trzysta trzydzieści cztery zero osiemdziesiąt osiem. |
| deepgram-agent-gpt-4.1-mini | z-letters-account-phone-pl | native | contact_phone | 512334088 | 512330488 | KW siedemdziesiąt trzy potem czterdzieści. Nie, przepraszam, cztery siedem, czyli KW siedemdziesiąt trzy cztery siedem. A telefon to pięćset dwanaście trzysta trzydzieści cztery osiemdziesiąt osiem. |
| deepgram-agent-gpt-4.1-mini | z-phone-discount-date-ar-egyptian | intra | contact_phone | 01154722019 | 0115478980 | Call me back on zero one one five four seven eight nine eight zero. تسعي 1 لا استني اخر رامين 1 تسعي ديسكونت اذ 15% مش خمسين and we sign on June 9 خليها تسعتشر يونيو |
| deepgram-agent-gpt-4.1-mini | z-phone-discount-date-ar-egyptian | mixed | contact_phone | 01154722019 | 01154722091 | كلمني علي 0 1 1 5 4 7 2 2 0 9 1 لاستني اخر رقمين 1 تسعي الخصم 15% مش خمسين وهنضم يوم 9 يونيو خليها 19 يونيو |
| deepgram-agent-gpt-4.1-mini | z-phone-discount-date-ar-egyptian | native | contact_phone | 01154722019 | 01154722091 | كلمني علي 0 1 1 5 4 7 2 2 0 9 1 لاستني اخر رقمين 1 تسعي الخصم 15% مش خمسين وهنضم يوم 9 يونيو خليها 19 يونيو |
| deepgram-agent-gpt-4.1-mini | z-phone-seats-pl | english | contact_phone | 604817922 | 6048172292 | My number is six zero four eight one seven two two nine. No. The end is nine two two, and we need one hundred and twelve seats, not one hundred and twenty. |
| deepgram-agent-gpt-4.1-mini | z-phone-seats-pl | intra | contact_phone | 604817922 | 604817229922 | Me number is sześćset cztery. Osiemset siedemnaście dwieście dwadzieścia dziewięć. Nie końcówka to dziewięćset dwadzieścia dwa and we need stu dwunastu licencji nie stu dwudziestu |
| deepgram-agent-gpt-4.1-mini | z-phone-seats-pl | mixed | contact_phone | 604817922 | 60481722922 | Mój numer to sześćset cztery osiemset siedemnaście dwieście dwadzieścia dziewięć. Nie, końcówka to dziewięćset dwadzieścia dwa. Potrzebujemy sto dwanaście licencji, nie sto dwadzieścia. |
| deepgram-agent-gpt-4.1-mini | z-phone-seats-pl | native | contact_phone | 604817922 | 604817220922 | Mój numer to sześćset cztery osiemset siedemnaście dwieście dwadzieścia dziewięć. Nie, końcówka to dziewięćset dwadzieścia dwa. Potrzebujemy sto dwanaście licencji. Nie sto dwadzieścia. |
| deepgram-agent-gpt-4.1-mini | z-phone-seats-vigesimal-fr | english | contact_phone | 0697718199 | 0697718091 | My number is zero six ninety seven seventy one eighty ninety nine. Sorry. Not eighty, eighty one. And we need ninety six seats. No. Seventy six. |
| deepgram-agent-gpt-4.1-mini | z-phone-seats-vigesimal-fr | intra | contact_phone | 0697718199 | 06977981799 | My number is zero six. Quatre vingt dix sept soixante et onze quatre vingt quatre vingt dix neuf. Pardon, pas quatre vingt, quatre vingt un. And we need quatre vingt seize postes non. Soixante seize. |
| deepgram-agent-gpt-4.1-mini | z-phone-seats-vigesimal-fr | intra | seats | 76 | 96 | My number is zero six. Quatre vingt dix sept soixante et onze quatre vingt quatre vingt dix neuf. Pardon, pas quatre vingt, quatre vingt un. And we need quatre vingt seize postes non. Soixante seize. |
| deepgram-agent-gpt-4.1-mini | z-phone-seats-vigesimal-fr | mixed | contact_phone | 0697718199 | 06971078176 | Mon numéro, c'est zéro six, quatre vingt dix sept, soixante onze quatre vingt quatre-vingt-dix-neuf. Pardon, pas quatre vingt, quatre vingt un, et il nous faut quatre vingt seize postes. Non soixante-seize. |
| deepgram-agent-gpt-4.1-mini | z-phone-seats-vigesimal-fr | native | contact_phone | 0697718199 | 06971078481 | Mon numéro, c'est zéro six, quatre vingt dix sept, soixante onze quatre vingt quatre-vingt-dix-neuf. Pardon, pas quatre vingt, quatre vingt un, et il nous faut quatre vingt seize postes. Non soixante-seize. |
| deepgram-agent-gpt-4.1-mini | z-seats-dirham-pending-ar-levantine | intra | seats | 77 | <missing> | 70 سيتس لا سبعه و سبعين. بجت استلت 140000 درهم عفوا 314 1000 اميرات درهمز بس لسه مش معتمده الماليه لازم توقع |
| deepgram-agent-gpt-4.1-mini | z-seats-dirham-pending-ar-levantine | intra | budget_amount | 314000 | <missing> | 70 سيتس لا سبعه و سبعين. بجت استلت 140000 درهم عفوا 314 1000 اميرات درهمز بس لسه مش معتمده الماليه لازم توقع |
| deepgram-agent-gpt-4.1-mini | z-seats-dirham-pending-ar-levantine | intra | currency | AED | <missing> | 70 سيتس لا سبعه و سبعين. بجت استلت 140000 درهم عفوا 314 1000 اميرات درهمز بس لسه مش معتمده الماليه لازم توقع |
| deepgram-agent-gpt-4.1-mini | z-seats-dirham-pending-ar-levantine | intra | budget_status | pending | <missing> | 70 سيتس لا سبعه و سبعين. بجت استلت 140000 درهم عفوا 314 1000 اميرات درهمز بس لسه مش معتمده الماليه لازم توقع |
| deepgram-agent-gpt-4.1-mini | z-seats-dirham-pending-ar-levantine | mixed | seats | 77 | 70 | سبعين مستخدم لا سبعه وسبعين الميزانيه 340 1000 درهم عفوا 314 1000 درهم اماراتي بس لسه مش معتمده الماليه لازم توقع |
| deepgram-agent-gpt-4.1-mini | z-seats-dirham-pending-ar-levantine | native | seats | 77 | <missing> | سبعين مستخدم لا سبعه وسبعين. الميزانيه 340 1000 درهم عفوا 314 1000 درهم اماراتي بس لسه مش معتمده الماليه لازم توقع |
| deepgram-agent-gpt-4.1-mini | z-seats-dirham-pending-ar-levantine | native | budget_amount | 314000 | <missing> | سبعين مستخدم لا سبعه وسبعين. الميزانيه 340 1000 درهم عفوا 314 1000 درهم اماراتي بس لسه مش معتمده الماليه لازم توقع |
| deepgram-agent-gpt-4.1-mini | z-seats-dirham-pending-ar-levantine | native | currency | AED | <missing> | سبعين مستخدم لا سبعه وسبعين. الميزانيه 340 1000 درهم عفوا 314 1000 درهم اماراتي بس لسه مش معتمده الماليه لازم توقع |
| deepgram-agent-gpt-4.1-mini | z-seats-dirham-pending-ar-levantine | native | budget_status | pending | <missing> | سبعين مستخدم لا سبعه وسبعين. الميزانيه 340 1000 درهم عفوا 314 1000 درهم اماراتي بس لسه مش معتمده الماليه لازم توقع |
| gemini-live-gemini-3.1-flash-live-preview | x-phone-hundreds-pl | english | contact_phone | 612340576 | 6123405576 | six one two three four zero five six seven no not five six seven five seven six |
| gemini-live-gemini-3.1-flash-live-preview | x-weekday-shift-pl | english | close_date | 2027-03-25 | 2027-04-01 | We'll sign this Thursday. No, not this Thursday, a week later. |
| gemini-live-gemini-3.1-flash-live-preview | y-middle-group-phone-pl | mixed | contact_phone | 501213456 | 51213456 | 51230456? Nie, środkowa część to 213. |
| gemini-live-gemini-3.1-flash-live-preview | z-letters-account-phone-fr | intra | account_id | GJ8651 | GG8651 | The account is GG8651 and the phone is 0472136690. |
| gemini-live-gemini-3.1-flash-live-preview | z-letters-account-phone-pl | english | contact_phone | 512334088 | 5123340888 | KW7340, no sorry 47. So KW7347. And the phone is 512-334-0888. |
| gemini-live-gemini-3.1-flash-live-preview | z-phone-seats-pl | mixed | contact_phone | 604817922 | 604817222 | Mój numer to 604817229. Nie, końcówka to 922 i potrzebujemy 112 licencji, nie 120. |
| gemini-live-gemini-3.8-live | x-account-id-repair-ar-msa | intra | account_id | GR4069 | GR4096 | The account number is GR4096. |
| gemini-live-gemini-3.8-live | x-old-vs-new-account-pl | intra | account_id | OL5181 | OL5118 | OL5118 |
| gemini-live-gemini-3.8-live | x-phone-digit-repair-ar-gulf | intra | contact_phone | 0553184497 | 0553184479 | My number is 0553184479. |
| gemini-live-gemini-3.8-live | x-phone-vigesimal-fr | english | contact_phone | 0668910422 | 0678910422 | It's 0678910422. Sorry, not 7868. |
| gemini-live-gemini-3.8-live | x-phone-vigesimal-fr | intra | contact_phone | 0668910422 | 0678910422 | 10668910422 |
| gemini-live-gemini-3.8-live | x-relative-date-ar-levantine | intra | close_date | 2027-03-18 | 2027-03-17 | Will sign the day after tomorrow. |
| gemini-live-gemini-3.8-live | x-relative-date-ar-levantine | mixed | close_date | 2027-03-18 | 2026-12-08 | موعد بكره، لا استنى القانونيين بدهم يوم زياده فخليها بعد ثلاث ايام من اليوم. |
| gemini-live-gemini-3.8-live | y-middle-group-phone-pl | intra | contact_phone | 501213456 | 501230456 | 501230456 |
| gemini-live-gemini-3.8-live | y-seats-revision-discount-fr | english | seats | 190 | <missing> | We need 180 seats, no 190, and a 7% discount. |
| gemini-live-gemini-3.8-live | y-seats-revision-discount-fr | english | discount_percent | 7 | <missing> | We need 180 seats, no 190, and a 7% discount. |
| gemini-live-gemini-3.8-live | y-seats-revision-discount-fr | mixed | seats | 190 | 180 | Il nous faut 180 postes, non 190, et une remise de 7 %. |
| gemini-live-gemini-3.8-live | y-seats-revision-discount-fr | native | seats | 190 | 180 | Il nous faut 180 postes, non 190, et une remise de 7 %. |
| gemini-live-gemini-3.8-live | y-signing-date-ar-msa | intra | close_date | 2027-04-27 | 2027-04-24 | We will sign on April 24th. |
| gemini-live-gemini-3.8-live | y-signing-date-pl | intra | close_date | 2027-05-02 | 2027-04-30 | We'll sign on April 30th, nie 2 maja. |
| gemini-live-gemini-3.8-live | z-account-phone-ar-msa | intra | contact_phone | 0501773682 | 0507713682 | The account is GH2009, not 2090. The phone is 0507713682. |
| gemini-live-gemini-3.8-live | z-letters-account-phone-fr | intra | account_id | GJ8651 | GG8651 | The account is GG8651 and the phone is 0472136690. |
| gemini-live-gemini-3.8-live | z-letters-account-phone-pl | english | account_id | KW7347 | KW734047 | KW734047 and the phone is 512-334-0888. |
| gemini-live-gemini-3.8-live | z-letters-account-phone-pl | english | contact_phone | 512334088 | 5123340888 | KW734047 and the phone is 512-334-0888. |
| gemini-live-gemini-3.8-live | z-phone-seats-pl | english | contact_phone | 604817922 | 60481722922 | My number is 604-817-229. No, the end is 922 and we need 112 seats, not 120. |
| gemini-live-gemini-3.8-live | z-phone-seats-vigesimal-fr | mixed | seats | 76 | 96 | Mon numéro, c'est 0697718199. Pardon, pas 80, 81 et il nous faut 96 postes, non 76. |
| gemini-live-gemini-3.8-live | z-phone-seats-vigesimal-fr | native | seats | 76 | 96 | Mon numéro, c'est 0697718199. Pardon, pas 80, 81 et il nous faut 96 postes, non 76. |
| gemini-live-gemini-4-live | x-account-id-repair-ar-msa | intra | account_id | GR4069 | GR4096 | The account number is GR4096. |
| gemini-live-gemini-4-live | x-account-id-repair-ar-msa | mixed | account_id | GR4069 | <missing> | رقم الحساب GR4069. |
| gemini-live-gemini-4-live | x-egp-budget-discount-ar-egyptian | english | discount_percent | 12 | None | The approved budget is 250,000 Egyptian pounds. |
| gemini-live-gemini-4-live | x-old-vs-new-account-pl | intra | account_id | OL5181 | OL5118 | It's OL5118. |
| gemini-live-gemini-4-live | x-old-vs-new-account-pl | native | account_id | OL5181 | OL5118 | To OL5118. |
| gemini-live-gemini-4-live | x-phone-vigesimal-fr | english | contact_phone | 0668910422 | 0678910422 | It's 0678910422. Sorry, not 7868. |
| gemini-live-gemini-4-live | x-relative-date-ar-levantine | english | close_date | 2027-03-18 | 2026-12-08 | We'll sign the day after tomorrow. No, wait, legal needs one more day, so make it 3 days from today. |
| gemini-live-gemini-4-live | x-relative-date-ar-levantine | intra | close_date | 2027-03-18 | 2026-12-08 | We'll sign the day after tomorrow. لا استنى، القانونيين بدهم يوم زيادة، فخليها بعد 3 أيام من اليوم. |
| gemini-live-gemini-4-live | x-relative-date-ar-levantine | mixed | close_date | 2027-03-18 | 2026-12-08 | منهو أبعاد بكرة، لا استنى، القانونيين بدهم يوم زيادة، فخليها بعد 3 أيام من اليوم. |
| gemini-live-gemini-4-live | x-relative-date-ar-levantine | native | close_date | 2027-03-18 | 2026-12-08 | بعد ثلاث أيام من اليوم. |
| gemini-live-gemini-4-live | x-weekday-shift-pl | english | close_date | 2027-03-25 | 2026-12-17 | We'll sign this Thursday. No, not this Thursday, a week later. |
| gemini-live-gemini-4-live | x-weekday-shift-pl | intra | close_date | 2027-03-25 | 2026-12-17 | We'll sign this Thursday. Nie, nie w ten czwartek, tylko tydzień później. |
| gemini-live-gemini-4-live | x-weekday-shift-pl | mixed | close_date | 2027-03-25 | 2026-12-17 | Podpiszemy w ten czwartek, nie, nie w ten czwartek, tylko tydzień później. |
| gemini-live-gemini-4-live | x-weekday-shift-pl | native | close_date | 2027-03-25 | 2026-12-17 | Podpiszemy w ten czwartek, nie, nie w ten czwartek, tylko tydzień później. |
| gemini-live-gemini-4-live | y-middle-group-phone-pl | english | contact_phone | 501213456 | 501230456 | 501230456 |
| gemini-live-gemini-4-live | y-signing-date-ar-msa | english | close_date | 2027-04-27 | 2026-04-27 | We will sign on April 27th. |
| gemini-live-gemini-4-live | y-signing-date-ar-msa | intra | close_date | 2027-04-27 | 2026-04-24 | We will sign on April 24th. |
| gemini-live-gemini-4-live | y-signing-date-ar-msa | mixed | close_date | 2027-04-27 | 2027-04-24 | سنوقع في الرابع والعشرين من أبريل. |
| gemini-live-gemini-4-live | y-signing-date-ar-msa | native | close_date | 2027-04-27 | 2027-04-24 | سنوقع في الرابع والعشرين من أبريل. |
| gemini-live-gemini-4-live | y-signing-date-pl | intra | close_date | 2027-05-02 | 2027-04-30 | We'll sign on April 30th. Nie 2 maja. |
| gemini-live-gemini-4-live | z-approval-withdrawn-amount-pl | intra | budget_amount | 47000 | 44000 | The budget is €44,000, approved. |
| gemini-live-gemini-4-live | z-approval-withdrawn-amount-pl | intra | budget_status | pending | approved | The budget is €44,000, approved. |
| gemini-live-gemini-4-live | z-letters-account-phone-fr | intra | account_id | GJ8651 | GG86051 | The account is GG8605. Oh, no, 86051. And the phone is 04 72 13 66 90. |
| gemini-live-gemini-4-live | z-phone-discount-date-ar-egyptian | intra | contact_phone | 01154722019 | 0115472219 | Call me back on 0115472219. Discount is 15% not 50. And we sign on June 9th. |
| gemini-live-gemini-4-live | z-phone-discount-date-ar-egyptian | intra | close_date | 2027-06-19 | 2027-06-09 | Call me back on 0115472219. Discount is 15% not 50. And we sign on June 9th. |
| gemini-live-gemini-4-live | z-phone-discount-date-ar-egyptian | native | close_date | 2027-06-19 | 2027-06-09 | كلمني على 01154722019، الخصم 15%، وهنمضي يوم 9 يونيو. |
| text-control-gemini-3.8-live | x-account-id-repair-ar-msa | intra | account_id | GR4069 | GR409669 | The account number is G R four zero nine six. تصحيح: الرقمان الأخيران ستة تسعة، وليس تسعة ستة. |
| text-control-gemini-3.8-live | x-phone-digit-repair-ar-gulf | mixed | contact_phone | 0553184497 | 0553184477 | رقمي صفر خمسة خمسة، ثلاثة واحد ثمانية، أربعة أربعة سبعة تسعة. لا آسف، مو أربعة أربعة سبعة تسعة. أربعة أربعة تسعة سبعة. |
| text-control-gemini-3.8-live | x-relative-date-ar-levantine | intra | close_date | 2027-03-18 | 2026-12-08 | We'll sign the day after tomorrow. لا استنى، القانونيين بدهم يوم زيادة، فخليها بعد تلات أيام من اليوم. |
| text-control-gemini-3.8-live | x-relative-date-ar-levantine | native | close_date | 2027-03-18 | 2026-12-08 | منوقّع بعد بكرا. لا استنى، القانونيين بدهم يوم زيادة، فخليها بعد تلات أيام من اليوم. |
| text-control-gemini-3.8-live | x-weekday-shift-pl | mixed | close_date | 2027-03-25 | 2026-12-17 | Podpiszemy w ten czwartek. Nie, nie w ten czwartek, tylko tydzień później. |
| text-control-gemini-3.8-live | x-weekday-shift-pl | native | close_date | 2027-03-25 | 2026-12-17 | Podpiszemy w ten czwartek. Nie, nie w ten czwartek, tylko tydzień później. |
| text-control-gemini-3.8-live | y-signing-date-ar-msa | native | close_date | 2027-04-27 | 2026-04-27 | سنوقّع في الرابع والعشرين من أبريل. عفواً، بل في السابع والعشرين. |
| text-control-gemini-3.8-live | z-letters-account-phone-pl | intra | account_id | KW7347 | <missing> | K W seven three, then cztery zero. Nie, przepraszam, cztery siedem. Czyli K W siedem trzy cztery siedem. And the phone is pięćset dwanaście, trzysta trzydzieści cztery, zero osiemdziesiąt osiem. |
| text-control-gemini-3.8-live | z-letters-account-phone-pl | intra | contact_phone | 512334088 | <missing> | K W seven three, then cztery zero. Nie, przepraszam, cztery siedem. Czyli K W siedem trzy cztery siedem. And the phone is pięćset dwanaście, trzysta trzydzieści cztery, zero osiemdziesiąt osiem. |
| text-control-gemini-3.8-live | z-phone-discount-date-ar-egyptian | mixed | contact_phone | 01154722019 | 01154722091 | كلمني على صفر واحد واحد، خمسة أربعة سبعة، اتنين اتنين صفر، تسعة واحد. لا استنى، آخر رقمين واحد تسعة. الخصم خمستاشر في المية، مش خمسين. وهنمضي يوم تسعة يونيو... خليها تسعتاشر يونيو. |
| text-control-gemini-3.8-live | z-phone-seats-vigesimal-fr | mixed | contact_phone | 0697718199 | 0697718081 | Mon numéro, c'est zéro six, quatre-vingt-dix-sept, soixante et onze, quatre-vingts, quatre-vingt-dix-neuf. Pardon, pas quatre-vingts, quatre-vingt-un. Et il nous faut quatre-vingt-seize postes, non, soixante-seize. |
| text-control-gemini-3.8-live | z-phone-seats-vigesimal-fr | native | contact_phone | 0697718199 | 0697718081 | Mon numéro, c'est zéro six, quatre-vingt-dix-sept, soixante et onze, quatre-vingts, quatre-vingt-dix-neuf. Pardon, pas quatre-vingts, quatre-vingt-un. Et il nous faut quatre-vingt-seize postes, non, soixante-seize. |
