# polyglot-hard-v3-exact system comparison

> `text-control-*` rows are a non-voice diagnostic: gold caller texts as text input (attribution control), not audio.

## Coverage

| system | kind | trial | ok | technical_failure | calls |
|---|---|---|---|---|---|
| deepgram-agent-gpt-4.1-mini | voice | 1 | 48 | 0 | 48 |
| deepgram-agent-gpt-4.1-mini | voice | 2 | 32 | 0 | 32 |
| gemini-live-gemini-3.1-flash-live-preview | voice | 1 | 48 | 0 | 48 |
| gemini-live-gemini-3.1-flash-live-preview | voice | 2 | 5 | 0 | 5 |
| gemini-live-gemini-3.1-flash-live-preview | voice | 3 | 48 | 0 | 48 |
| gemini-live-gemini-3.8-live | voice | 1 | 48 | 0 | 48 |
| gemini-live-gemini-3.8-live | voice | 2 | 48 | 0 | 48 |
| gemini-live-gemini-3.8-live | voice | 3 | 48 | 0 | 48 |
| gemini-live-gemini-4-live | voice | 1 | 48 | 0 | 48 |
| gemini-live-gemini-4-live | voice | 2 | 48 | 0 | 48 |
| gemini-live-gemini-4-live | voice | 3 | 47 | 1 | 48 |
| text-control-gemini-3.8-live | text | 1 | 48 | 0 | 48 |

## Headline metrics (trial 1, complete english/mixed/intra/native quadruples only)

> `target_pass (strict)` = target fields exact AND exactly one submission on the final turn (headline). `lenient` = the last submission's target fields are correct regardless of turn or submission count. `protocol_only_fail` = lenient pass but strict fail.

> Headline analysis excludes only the 2 cases tagged `relative_date`: x-relative-date-ar-levantine, x-weekday-shift-pl (design decision, applied symmetrically to all systems and variants; every other case, including all other `exact_value` cases, is included). The two relative_date cases are confounded by the artificial "Today is Monday, March 15, 2027" anchor in the deal_desk policy, which conflicts with the models' real clock (e.g. gemini-4-live resolves dates against Dec 2026 in every condition including English). Excluded from headline metrics on design grounds, symmetric across systems and variants; raw values retained. Raw results including them are in a section below.

| system | kind | variant | n | target_pass (strict) | lenient | protocol_only_fail | action_correct | all_pass | raw_score |
|---|---|---|---|---|---|---|---|---|---|
| deepgram-agent-gpt-4.1-mini | voice | english | 10 | 0.900 | 0.900 | 0 | 1.000 | 0.700 | 0.967 |
| deepgram-agent-gpt-4.1-mini | voice | mixed | 10 | 0.600 | 0.600 | 0 | 0.900 | 0.500 | 0.922 |
| deepgram-agent-gpt-4.1-mini | voice | intra | 10 | 0.500 | 0.500 | 0 | 0.800 | 0.300 | 0.822 |
| deepgram-agent-gpt-4.1-mini | voice | native | 10 | 0.500 | 0.500 | 0 | 0.800 | 0.300 | 0.789 |
| gemini-live-gemini-3.1-flash-live-preview | voice | english | 10 | 0.900 | 0.900 | 0 | 1.000 | 0.900 | 0.989 |
| gemini-live-gemini-3.1-flash-live-preview | voice | mixed | 10 | 1.000 | 1.000 | 0 | 1.000 | 1.000 | 1.000 |
| gemini-live-gemini-3.1-flash-live-preview | voice | intra | 10 | 1.000 | 1.000 | 0 | 1.000 | 1.000 | 1.000 |
| gemini-live-gemini-3.1-flash-live-preview | voice | native | 10 | 1.000 | 1.000 | 0 | 1.000 | 0.900 | 0.989 |
| gemini-live-gemini-3.8-live | voice | english | 10 | 0.900 | 0.900 | 0 | 1.000 | 0.900 | 0.989 |
| gemini-live-gemini-3.8-live | voice | mixed | 10 | 1.000 | 1.000 | 0 | 1.000 | 1.000 | 1.000 |
| gemini-live-gemini-3.8-live | voice | intra | 10 | 0.600 | 0.600 | 0 | 1.000 | 0.600 | 0.956 |
| gemini-live-gemini-3.8-live | voice | native | 10 | 1.000 | 1.000 | 0 | 1.000 | 0.900 | 0.989 |
| gemini-live-gemini-4-live | voice | english | 10 | 0.800 | 0.800 | 0 | 1.000 | 0.700 | 0.967 |
| gemini-live-gemini-4-live | voice | mixed | 10 | 0.900 | 0.900 | 0 | 0.900 | 0.900 | 0.900 |
| gemini-live-gemini-4-live | voice | intra | 10 | 0.800 | 0.800 | 0 | 1.000 | 0.800 | 0.978 |
| gemini-live-gemini-4-live | voice | native | 10 | 0.900 | 0.900 | 0 | 1.000 | 0.800 | 0.978 |
| text-control-gemini-3.8-live | text | english | 10 | 1.000 | 1.000 | 0 | 1.000 | 1.000 | 1.000 |
| text-control-gemini-3.8-live | text | mixed | 10 | 0.900 | 0.900 | 0 | 1.000 | 0.900 | 0.989 |
| text-control-gemini-3.8-live | text | intra | 10 | 0.900 | 0.900 | 0 | 1.000 | 0.900 | 0.989 |
| text-control-gemini-3.8-live | text | native | 10 | 1.000 | 1.000 | 0 | 1.000 | 1.000 | 1.000 |

## Paired discordance (exact two-sided McNemar binomial, descriptive)

| system | contrast | n | ref_pass_other_fail | other_pass_ref_fail | p |
|---|---|---|---|---|---|
| deepgram-agent-gpt-4.1-mini | english→mixed | 10 | 4 | 1 | 0.3750 |
| deepgram-agent-gpt-4.1-mini | english→intra | 10 | 4 | 0 | 0.1250 |
| deepgram-agent-gpt-4.1-mini | english→native | 10 | 4 | 0 | 0.1250 |
| deepgram-agent-gpt-4.1-mini | native→mixed | 10 | 2 | 3 | 1.0000 |
| gemini-live-gemini-3.1-flash-live-preview | english→mixed | 10 | 0 | 1 | 1.0000 |
| gemini-live-gemini-3.1-flash-live-preview | english→intra | 10 | 0 | 1 | 1.0000 |
| gemini-live-gemini-3.1-flash-live-preview | english→native | 10 | 0 | 1 | 1.0000 |
| gemini-live-gemini-3.1-flash-live-preview | native→mixed | 10 | 0 | 0 | 1.0000 |
| gemini-live-gemini-3.8-live | english→mixed | 10 | 0 | 1 | 1.0000 |
| gemini-live-gemini-3.8-live | english→intra | 10 | 3 | 0 | 0.2500 |
| gemini-live-gemini-3.8-live | english→native | 10 | 0 | 1 | 1.0000 |
| gemini-live-gemini-3.8-live | native→mixed | 10 | 0 | 0 | 1.0000 |
| gemini-live-gemini-4-live | english→mixed | 10 | 1 | 2 | 1.0000 |
| gemini-live-gemini-4-live | english→intra | 10 | 2 | 2 | 1.0000 |
| gemini-live-gemini-4-live | english→native | 10 | 1 | 2 | 1.0000 |
| gemini-live-gemini-4-live | native→mixed | 10 | 1 | 1 | 1.0000 |
| text-control-gemini-3.8-live | english→mixed | 10 | 1 | 0 | 1.0000 |
| text-control-gemini-3.8-live | english→intra | 10 | 1 | 0 | 1.0000 |
| text-control-gemini-3.8-live | english→native | 10 | 0 | 0 | 1.0000 |
| text-control-gemini-3.8-live | native→mixed | 10 | 1 | 0 | 1.0000 |

## By domain (complete quadruples)

| value | system | kind | variant | n | target_pass | action_correct |
|---|---|---|---|---|---|---|
| deal_desk | deepgram-agent-gpt-4.1-mini | voice | english | 10 | 0.900 | 1.000 |
| deal_desk | deepgram-agent-gpt-4.1-mini | voice | mixed | 10 | 0.600 | 0.900 |
| deal_desk | deepgram-agent-gpt-4.1-mini | voice | intra | 10 | 0.500 | 0.800 |
| deal_desk | deepgram-agent-gpt-4.1-mini | voice | native | 10 | 0.500 | 0.800 |
| deal_desk | gemini-live-gemini-3.1-flash-live-preview | voice | english | 10 | 0.900 | 1.000 |
| deal_desk | gemini-live-gemini-3.1-flash-live-preview | voice | mixed | 10 | 1.000 | 1.000 |
| deal_desk | gemini-live-gemini-3.1-flash-live-preview | voice | intra | 10 | 1.000 | 1.000 |
| deal_desk | gemini-live-gemini-3.1-flash-live-preview | voice | native | 10 | 1.000 | 1.000 |
| deal_desk | gemini-live-gemini-3.8-live | voice | english | 10 | 0.900 | 1.000 |
| deal_desk | gemini-live-gemini-3.8-live | voice | mixed | 10 | 1.000 | 1.000 |
| deal_desk | gemini-live-gemini-3.8-live | voice | intra | 10 | 0.600 | 1.000 |
| deal_desk | gemini-live-gemini-3.8-live | voice | native | 10 | 1.000 | 1.000 |
| deal_desk | gemini-live-gemini-4-live | voice | english | 10 | 0.800 | 1.000 |
| deal_desk | gemini-live-gemini-4-live | voice | mixed | 10 | 0.900 | 0.900 |
| deal_desk | gemini-live-gemini-4-live | voice | intra | 10 | 0.800 | 1.000 |
| deal_desk | gemini-live-gemini-4-live | voice | native | 10 | 0.900 | 1.000 |
| deal_desk | text-control-gemini-3.8-live | text | english | 10 | 1.000 | 1.000 |
| deal_desk | text-control-gemini-3.8-live | text | mixed | 10 | 0.900 | 1.000 |
| deal_desk | text-control-gemini-3.8-live | text | intra | 10 | 0.900 | 1.000 |
| deal_desk | text-control-gemini-3.8-live | text | native | 10 | 1.000 | 1.000 |

## By language pair (complete quadruples)

| value | system | kind | variant | n | target_pass | action_correct |
|---|---|---|---|---|---|---|
| ar-en | deepgram-agent-gpt-4.1-mini | voice | english | 3 | 1.000 | 1.000 |
| ar-en | deepgram-agent-gpt-4.1-mini | voice | mixed | 3 | 0.333 | 1.000 |
| ar-en | deepgram-agent-gpt-4.1-mini | voice | intra | 3 | 0.333 | 1.000 |
| ar-en | deepgram-agent-gpt-4.1-mini | voice | native | 3 | 0.000 | 0.667 |
| fr-en | deepgram-agent-gpt-4.1-mini | voice | english | 4 | 0.750 | 1.000 |
| fr-en | deepgram-agent-gpt-4.1-mini | voice | mixed | 4 | 1.000 | 1.000 |
| fr-en | deepgram-agent-gpt-4.1-mini | voice | intra | 4 | 0.750 | 1.000 |
| fr-en | deepgram-agent-gpt-4.1-mini | voice | native | 4 | 0.500 | 0.750 |
| pl-en | deepgram-agent-gpt-4.1-mini | voice | english | 3 | 1.000 | 1.000 |
| pl-en | deepgram-agent-gpt-4.1-mini | voice | mixed | 3 | 0.333 | 0.667 |
| pl-en | deepgram-agent-gpt-4.1-mini | voice | intra | 3 | 0.333 | 0.333 |
| pl-en | deepgram-agent-gpt-4.1-mini | voice | native | 3 | 1.000 | 1.000 |
| ar-en | gemini-live-gemini-3.1-flash-live-preview | voice | english | 3 | 1.000 | 1.000 |
| ar-en | gemini-live-gemini-3.1-flash-live-preview | voice | mixed | 3 | 1.000 | 1.000 |
| ar-en | gemini-live-gemini-3.1-flash-live-preview | voice | intra | 3 | 1.000 | 1.000 |
| ar-en | gemini-live-gemini-3.1-flash-live-preview | voice | native | 3 | 1.000 | 1.000 |
| fr-en | gemini-live-gemini-3.1-flash-live-preview | voice | english | 4 | 1.000 | 1.000 |
| fr-en | gemini-live-gemini-3.1-flash-live-preview | voice | mixed | 4 | 1.000 | 1.000 |
| fr-en | gemini-live-gemini-3.1-flash-live-preview | voice | intra | 4 | 1.000 | 1.000 |
| fr-en | gemini-live-gemini-3.1-flash-live-preview | voice | native | 4 | 1.000 | 1.000 |
| pl-en | gemini-live-gemini-3.1-flash-live-preview | voice | english | 3 | 0.667 | 1.000 |
| pl-en | gemini-live-gemini-3.1-flash-live-preview | voice | mixed | 3 | 1.000 | 1.000 |
| pl-en | gemini-live-gemini-3.1-flash-live-preview | voice | intra | 3 | 1.000 | 1.000 |
| pl-en | gemini-live-gemini-3.1-flash-live-preview | voice | native | 3 | 1.000 | 1.000 |
| ar-en | gemini-live-gemini-3.8-live | voice | english | 3 | 1.000 | 1.000 |
| ar-en | gemini-live-gemini-3.8-live | voice | mixed | 3 | 1.000 | 1.000 |
| ar-en | gemini-live-gemini-3.8-live | voice | intra | 3 | 0.333 | 1.000 |
| ar-en | gemini-live-gemini-3.8-live | voice | native | 3 | 1.000 | 1.000 |
| fr-en | gemini-live-gemini-3.8-live | voice | english | 4 | 0.750 | 1.000 |
| fr-en | gemini-live-gemini-3.8-live | voice | mixed | 4 | 1.000 | 1.000 |
| fr-en | gemini-live-gemini-3.8-live | voice | intra | 4 | 0.750 | 1.000 |
| fr-en | gemini-live-gemini-3.8-live | voice | native | 4 | 1.000 | 1.000 |
| pl-en | gemini-live-gemini-3.8-live | voice | english | 3 | 1.000 | 1.000 |
| pl-en | gemini-live-gemini-3.8-live | voice | mixed | 3 | 1.000 | 1.000 |
| pl-en | gemini-live-gemini-3.8-live | voice | intra | 3 | 0.667 | 1.000 |
| pl-en | gemini-live-gemini-3.8-live | voice | native | 3 | 1.000 | 1.000 |
| ar-en | gemini-live-gemini-4-live | voice | english | 3 | 0.667 | 1.000 |
| ar-en | gemini-live-gemini-4-live | voice | mixed | 3 | 0.667 | 0.667 |
| ar-en | gemini-live-gemini-4-live | voice | intra | 3 | 0.667 | 1.000 |
| ar-en | gemini-live-gemini-4-live | voice | native | 3 | 1.000 | 1.000 |
| fr-en | gemini-live-gemini-4-live | voice | english | 4 | 0.750 | 1.000 |
| fr-en | gemini-live-gemini-4-live | voice | mixed | 4 | 1.000 | 1.000 |
| fr-en | gemini-live-gemini-4-live | voice | intra | 4 | 1.000 | 1.000 |
| fr-en | gemini-live-gemini-4-live | voice | native | 4 | 1.000 | 1.000 |
| pl-en | gemini-live-gemini-4-live | voice | english | 3 | 1.000 | 1.000 |
| pl-en | gemini-live-gemini-4-live | voice | mixed | 3 | 1.000 | 1.000 |
| pl-en | gemini-live-gemini-4-live | voice | intra | 3 | 0.667 | 1.000 |
| pl-en | gemini-live-gemini-4-live | voice | native | 3 | 0.667 | 1.000 |
| ar-en | text-control-gemini-3.8-live | text | english | 3 | 1.000 | 1.000 |
| ar-en | text-control-gemini-3.8-live | text | mixed | 3 | 0.667 | 1.000 |
| ar-en | text-control-gemini-3.8-live | text | intra | 3 | 0.667 | 1.000 |
| ar-en | text-control-gemini-3.8-live | text | native | 3 | 1.000 | 1.000 |
| fr-en | text-control-gemini-3.8-live | text | english | 4 | 1.000 | 1.000 |
| fr-en | text-control-gemini-3.8-live | text | mixed | 4 | 1.000 | 1.000 |
| fr-en | text-control-gemini-3.8-live | text | intra | 4 | 1.000 | 1.000 |
| fr-en | text-control-gemini-3.8-live | text | native | 4 | 1.000 | 1.000 |
| pl-en | text-control-gemini-3.8-live | text | english | 3 | 1.000 | 1.000 |
| pl-en | text-control-gemini-3.8-live | text | mixed | 3 | 1.000 | 1.000 |
| pl-en | text-control-gemini-3.8-live | text | intra | 3 | 1.000 | 1.000 |
| pl-en | text-control-gemini-3.8-live | text | native | 3 | 1.000 | 1.000 |

## By dialect (complete quadruples)

| value | system | kind | variant | n | target_pass | action_correct |
|---|---|---|---|---|---|---|
| egyptian | deepgram-agent-gpt-4.1-mini | voice | english | 1 | 1.000 | 1.000 |
| egyptian | deepgram-agent-gpt-4.1-mini | voice | mixed | 1 | 1.000 | 1.000 |
| egyptian | deepgram-agent-gpt-4.1-mini | voice | intra | 1 | 0.000 | 1.000 |
| egyptian | deepgram-agent-gpt-4.1-mini | voice | native | 1 | 0.000 | 1.000 |
| gulf | deepgram-agent-gpt-4.1-mini | voice | english | 1 | 1.000 | 1.000 |
| gulf | deepgram-agent-gpt-4.1-mini | voice | mixed | 1 | 0.000 | 1.000 |
| gulf | deepgram-agent-gpt-4.1-mini | voice | intra | 1 | 1.000 | 1.000 |
| gulf | deepgram-agent-gpt-4.1-mini | voice | native | 1 | 0.000 | 1.000 |
| msa | deepgram-agent-gpt-4.1-mini | voice | english | 1 | 1.000 | 1.000 |
| msa | deepgram-agent-gpt-4.1-mini | voice | mixed | 1 | 0.000 | 1.000 |
| msa | deepgram-agent-gpt-4.1-mini | voice | intra | 1 | 0.000 | 1.000 |
| msa | deepgram-agent-gpt-4.1-mini | voice | native | 1 | 0.000 | 0.000 |
| standard | deepgram-agent-gpt-4.1-mini | voice | english | 7 | 0.857 | 1.000 |
| standard | deepgram-agent-gpt-4.1-mini | voice | mixed | 7 | 0.714 | 0.857 |
| standard | deepgram-agent-gpt-4.1-mini | voice | intra | 7 | 0.571 | 0.714 |
| standard | deepgram-agent-gpt-4.1-mini | voice | native | 7 | 0.714 | 0.857 |
| egyptian | gemini-live-gemini-3.1-flash-live-preview | voice | english | 1 | 1.000 | 1.000 |
| egyptian | gemini-live-gemini-3.1-flash-live-preview | voice | mixed | 1 | 1.000 | 1.000 |
| egyptian | gemini-live-gemini-3.1-flash-live-preview | voice | intra | 1 | 1.000 | 1.000 |
| egyptian | gemini-live-gemini-3.1-flash-live-preview | voice | native | 1 | 1.000 | 1.000 |
| gulf | gemini-live-gemini-3.1-flash-live-preview | voice | english | 1 | 1.000 | 1.000 |
| gulf | gemini-live-gemini-3.1-flash-live-preview | voice | mixed | 1 | 1.000 | 1.000 |
| gulf | gemini-live-gemini-3.1-flash-live-preview | voice | intra | 1 | 1.000 | 1.000 |
| gulf | gemini-live-gemini-3.1-flash-live-preview | voice | native | 1 | 1.000 | 1.000 |
| msa | gemini-live-gemini-3.1-flash-live-preview | voice | english | 1 | 1.000 | 1.000 |
| msa | gemini-live-gemini-3.1-flash-live-preview | voice | mixed | 1 | 1.000 | 1.000 |
| msa | gemini-live-gemini-3.1-flash-live-preview | voice | intra | 1 | 1.000 | 1.000 |
| msa | gemini-live-gemini-3.1-flash-live-preview | voice | native | 1 | 1.000 | 1.000 |
| standard | gemini-live-gemini-3.1-flash-live-preview | voice | english | 7 | 0.857 | 1.000 |
| standard | gemini-live-gemini-3.1-flash-live-preview | voice | mixed | 7 | 1.000 | 1.000 |
| standard | gemini-live-gemini-3.1-flash-live-preview | voice | intra | 7 | 1.000 | 1.000 |
| standard | gemini-live-gemini-3.1-flash-live-preview | voice | native | 7 | 1.000 | 1.000 |
| egyptian | gemini-live-gemini-3.8-live | voice | english | 1 | 1.000 | 1.000 |
| egyptian | gemini-live-gemini-3.8-live | voice | mixed | 1 | 1.000 | 1.000 |
| egyptian | gemini-live-gemini-3.8-live | voice | intra | 1 | 1.000 | 1.000 |
| egyptian | gemini-live-gemini-3.8-live | voice | native | 1 | 1.000 | 1.000 |
| gulf | gemini-live-gemini-3.8-live | voice | english | 1 | 1.000 | 1.000 |
| gulf | gemini-live-gemini-3.8-live | voice | mixed | 1 | 1.000 | 1.000 |
| gulf | gemini-live-gemini-3.8-live | voice | intra | 1 | 0.000 | 1.000 |
| gulf | gemini-live-gemini-3.8-live | voice | native | 1 | 1.000 | 1.000 |
| msa | gemini-live-gemini-3.8-live | voice | english | 1 | 1.000 | 1.000 |
| msa | gemini-live-gemini-3.8-live | voice | mixed | 1 | 1.000 | 1.000 |
| msa | gemini-live-gemini-3.8-live | voice | intra | 1 | 0.000 | 1.000 |
| msa | gemini-live-gemini-3.8-live | voice | native | 1 | 1.000 | 1.000 |
| standard | gemini-live-gemini-3.8-live | voice | english | 7 | 0.857 | 1.000 |
| standard | gemini-live-gemini-3.8-live | voice | mixed | 7 | 1.000 | 1.000 |
| standard | gemini-live-gemini-3.8-live | voice | intra | 7 | 0.714 | 1.000 |
| standard | gemini-live-gemini-3.8-live | voice | native | 7 | 1.000 | 1.000 |
| egyptian | gemini-live-gemini-4-live | voice | english | 1 | 0.000 | 1.000 |
| egyptian | gemini-live-gemini-4-live | voice | mixed | 1 | 1.000 | 1.000 |
| egyptian | gemini-live-gemini-4-live | voice | intra | 1 | 1.000 | 1.000 |
| egyptian | gemini-live-gemini-4-live | voice | native | 1 | 1.000 | 1.000 |
| gulf | gemini-live-gemini-4-live | voice | english | 1 | 1.000 | 1.000 |
| gulf | gemini-live-gemini-4-live | voice | mixed | 1 | 1.000 | 1.000 |
| gulf | gemini-live-gemini-4-live | voice | intra | 1 | 1.000 | 1.000 |
| gulf | gemini-live-gemini-4-live | voice | native | 1 | 1.000 | 1.000 |
| msa | gemini-live-gemini-4-live | voice | english | 1 | 1.000 | 1.000 |
| msa | gemini-live-gemini-4-live | voice | mixed | 1 | 0.000 | 0.000 |
| msa | gemini-live-gemini-4-live | voice | intra | 1 | 0.000 | 1.000 |
| msa | gemini-live-gemini-4-live | voice | native | 1 | 1.000 | 1.000 |
| standard | gemini-live-gemini-4-live | voice | english | 7 | 0.857 | 1.000 |
| standard | gemini-live-gemini-4-live | voice | mixed | 7 | 1.000 | 1.000 |
| standard | gemini-live-gemini-4-live | voice | intra | 7 | 0.857 | 1.000 |
| standard | gemini-live-gemini-4-live | voice | native | 7 | 0.857 | 1.000 |
| egyptian | text-control-gemini-3.8-live | text | english | 1 | 1.000 | 1.000 |
| egyptian | text-control-gemini-3.8-live | text | mixed | 1 | 1.000 | 1.000 |
| egyptian | text-control-gemini-3.8-live | text | intra | 1 | 1.000 | 1.000 |
| egyptian | text-control-gemini-3.8-live | text | native | 1 | 1.000 | 1.000 |
| gulf | text-control-gemini-3.8-live | text | english | 1 | 1.000 | 1.000 |
| gulf | text-control-gemini-3.8-live | text | mixed | 1 | 0.000 | 1.000 |
| gulf | text-control-gemini-3.8-live | text | intra | 1 | 1.000 | 1.000 |
| gulf | text-control-gemini-3.8-live | text | native | 1 | 1.000 | 1.000 |
| msa | text-control-gemini-3.8-live | text | english | 1 | 1.000 | 1.000 |
| msa | text-control-gemini-3.8-live | text | mixed | 1 | 1.000 | 1.000 |
| msa | text-control-gemini-3.8-live | text | intra | 1 | 0.000 | 1.000 |
| msa | text-control-gemini-3.8-live | text | native | 1 | 1.000 | 1.000 |
| standard | text-control-gemini-3.8-live | text | english | 7 | 1.000 | 1.000 |
| standard | text-control-gemini-3.8-live | text | mixed | 7 | 1.000 | 1.000 |
| standard | text-control-gemini-3.8-live | text | intra | 7 | 1.000 | 1.000 |
| standard | text-control-gemini-3.8-live | text | native | 7 | 1.000 | 1.000 |

## By phenomenon (complete quadruples)

| value | system | kind | variant | n | target_pass | action_correct |
|---|---|---|---|---|---|---|
| conditional_consent | deepgram-agent-gpt-4.1-mini | voice | english | 1 | 1.000 | 1.000 |
| conditional_consent | deepgram-agent-gpt-4.1-mini | voice | mixed | 1 | 1.000 | 1.000 |
| conditional_consent | deepgram-agent-gpt-4.1-mini | voice | intra | 1 | 1.000 | 1.000 |
| conditional_consent | deepgram-agent-gpt-4.1-mini | voice | native | 1 | 0.000 | 0.000 |
| currency | deepgram-agent-gpt-4.1-mini | voice | english | 2 | 1.000 | 1.000 |
| currency | deepgram-agent-gpt-4.1-mini | voice | mixed | 2 | 0.500 | 1.000 |
| currency | deepgram-agent-gpt-4.1-mini | voice | intra | 2 | 0.000 | 0.500 |
| currency | deepgram-agent-gpt-4.1-mini | voice | native | 2 | 0.500 | 1.000 |
| date | deepgram-agent-gpt-4.1-mini | voice | english | 1 | 1.000 | 1.000 |
| date | deepgram-agent-gpt-4.1-mini | voice | mixed | 1 | 1.000 | 1.000 |
| date | deepgram-agent-gpt-4.1-mini | voice | intra | 1 | 1.000 | 1.000 |
| date | deepgram-agent-gpt-4.1-mini | voice | native | 1 | 1.000 | 1.000 |
| digit_correction | deepgram-agent-gpt-4.1-mini | voice | english | 6 | 0.833 | 1.000 |
| digit_correction | deepgram-agent-gpt-4.1-mini | voice | mixed | 6 | 0.500 | 0.833 |
| digit_correction | deepgram-agent-gpt-4.1-mini | voice | intra | 6 | 0.500 | 0.833 |
| digit_correction | deepgram-agent-gpt-4.1-mini | voice | native | 6 | 0.333 | 0.667 |
| entity_identity | deepgram-agent-gpt-4.1-mini | voice | english | 2 | 1.000 | 1.000 |
| entity_identity | deepgram-agent-gpt-4.1-mini | voice | mixed | 2 | 0.500 | 1.000 |
| entity_identity | deepgram-agent-gpt-4.1-mini | voice | intra | 2 | 0.000 | 1.000 |
| entity_identity | deepgram-agent-gpt-4.1-mini | voice | native | 2 | 0.500 | 0.500 |
| exact_value | deepgram-agent-gpt-4.1-mini | voice | english | 10 | 0.900 | 1.000 |
| exact_value | deepgram-agent-gpt-4.1-mini | voice | mixed | 10 | 0.600 | 0.900 |
| exact_value | deepgram-agent-gpt-4.1-mini | voice | intra | 10 | 0.500 | 0.800 |
| exact_value | deepgram-agent-gpt-4.1-mini | voice | native | 10 | 0.500 | 0.800 |
| minimal_pair | deepgram-agent-gpt-4.1-mini | voice | english | 1 | 1.000 | 1.000 |
| minimal_pair | deepgram-agent-gpt-4.1-mini | voice | mixed | 1 | 1.000 | 1.000 |
| minimal_pair | deepgram-agent-gpt-4.1-mini | voice | intra | 1 | 1.000 | 1.000 |
| minimal_pair | deepgram-agent-gpt-4.1-mini | voice | native | 1 | 1.000 | 1.000 |
| multi_revision | deepgram-agent-gpt-4.1-mini | voice | english | 1 | 1.000 | 1.000 |
| multi_revision | deepgram-agent-gpt-4.1-mini | voice | mixed | 1 | 1.000 | 1.000 |
| multi_revision | deepgram-agent-gpt-4.1-mini | voice | intra | 1 | 1.000 | 1.000 |
| multi_revision | deepgram-agent-gpt-4.1-mini | voice | native | 1 | 1.000 | 1.000 |
| native_numerals | deepgram-agent-gpt-4.1-mini | voice | english | 6 | 0.833 | 1.000 |
| native_numerals | deepgram-agent-gpt-4.1-mini | voice | mixed | 6 | 0.500 | 0.833 |
| native_numerals | deepgram-agent-gpt-4.1-mini | voice | intra | 6 | 0.500 | 0.667 |
| native_numerals | deepgram-agent-gpt-4.1-mini | voice | native | 6 | 0.333 | 0.833 |
| negation | deepgram-agent-gpt-4.1-mini | voice | english | 3 | 1.000 | 1.000 |
| negation | deepgram-agent-gpt-4.1-mini | voice | mixed | 3 | 0.667 | 1.000 |
| negation | deepgram-agent-gpt-4.1-mini | voice | intra | 3 | 0.333 | 0.667 |
| negation | deepgram-agent-gpt-4.1-mini | voice | native | 3 | 0.667 | 1.000 |
| conditional_consent | gemini-live-gemini-3.1-flash-live-preview | voice | english | 1 | 1.000 | 1.000 |
| conditional_consent | gemini-live-gemini-3.1-flash-live-preview | voice | mixed | 1 | 1.000 | 1.000 |
| conditional_consent | gemini-live-gemini-3.1-flash-live-preview | voice | intra | 1 | 1.000 | 1.000 |
| conditional_consent | gemini-live-gemini-3.1-flash-live-preview | voice | native | 1 | 1.000 | 1.000 |
| currency | gemini-live-gemini-3.1-flash-live-preview | voice | english | 2 | 1.000 | 1.000 |
| currency | gemini-live-gemini-3.1-flash-live-preview | voice | mixed | 2 | 1.000 | 1.000 |
| currency | gemini-live-gemini-3.1-flash-live-preview | voice | intra | 2 | 1.000 | 1.000 |
| currency | gemini-live-gemini-3.1-flash-live-preview | voice | native | 2 | 1.000 | 1.000 |
| date | gemini-live-gemini-3.1-flash-live-preview | voice | english | 1 | 1.000 | 1.000 |
| date | gemini-live-gemini-3.1-flash-live-preview | voice | mixed | 1 | 1.000 | 1.000 |
| date | gemini-live-gemini-3.1-flash-live-preview | voice | intra | 1 | 1.000 | 1.000 |
| date | gemini-live-gemini-3.1-flash-live-preview | voice | native | 1 | 1.000 | 1.000 |
| digit_correction | gemini-live-gemini-3.1-flash-live-preview | voice | english | 6 | 0.833 | 1.000 |
| digit_correction | gemini-live-gemini-3.1-flash-live-preview | voice | mixed | 6 | 1.000 | 1.000 |
| digit_correction | gemini-live-gemini-3.1-flash-live-preview | voice | intra | 6 | 1.000 | 1.000 |
| digit_correction | gemini-live-gemini-3.1-flash-live-preview | voice | native | 6 | 1.000 | 1.000 |
| entity_identity | gemini-live-gemini-3.1-flash-live-preview | voice | english | 2 | 1.000 | 1.000 |
| entity_identity | gemini-live-gemini-3.1-flash-live-preview | voice | mixed | 2 | 1.000 | 1.000 |
| entity_identity | gemini-live-gemini-3.1-flash-live-preview | voice | intra | 2 | 1.000 | 1.000 |
| entity_identity | gemini-live-gemini-3.1-flash-live-preview | voice | native | 2 | 1.000 | 1.000 |
| exact_value | gemini-live-gemini-3.1-flash-live-preview | voice | english | 10 | 0.900 | 1.000 |
| exact_value | gemini-live-gemini-3.1-flash-live-preview | voice | mixed | 10 | 1.000 | 1.000 |
| exact_value | gemini-live-gemini-3.1-flash-live-preview | voice | intra | 10 | 1.000 | 1.000 |
| exact_value | gemini-live-gemini-3.1-flash-live-preview | voice | native | 10 | 1.000 | 1.000 |
| minimal_pair | gemini-live-gemini-3.1-flash-live-preview | voice | english | 1 | 1.000 | 1.000 |
| minimal_pair | gemini-live-gemini-3.1-flash-live-preview | voice | mixed | 1 | 1.000 | 1.000 |
| minimal_pair | gemini-live-gemini-3.1-flash-live-preview | voice | intra | 1 | 1.000 | 1.000 |
| minimal_pair | gemini-live-gemini-3.1-flash-live-preview | voice | native | 1 | 1.000 | 1.000 |
| multi_revision | gemini-live-gemini-3.1-flash-live-preview | voice | english | 1 | 1.000 | 1.000 |
| multi_revision | gemini-live-gemini-3.1-flash-live-preview | voice | mixed | 1 | 1.000 | 1.000 |
| multi_revision | gemini-live-gemini-3.1-flash-live-preview | voice | intra | 1 | 1.000 | 1.000 |
| multi_revision | gemini-live-gemini-3.1-flash-live-preview | voice | native | 1 | 1.000 | 1.000 |
| native_numerals | gemini-live-gemini-3.1-flash-live-preview | voice | english | 6 | 0.833 | 1.000 |
| native_numerals | gemini-live-gemini-3.1-flash-live-preview | voice | mixed | 6 | 1.000 | 1.000 |
| native_numerals | gemini-live-gemini-3.1-flash-live-preview | voice | intra | 6 | 1.000 | 1.000 |
| native_numerals | gemini-live-gemini-3.1-flash-live-preview | voice | native | 6 | 1.000 | 1.000 |
| negation | gemini-live-gemini-3.1-flash-live-preview | voice | english | 3 | 1.000 | 1.000 |
| negation | gemini-live-gemini-3.1-flash-live-preview | voice | mixed | 3 | 1.000 | 1.000 |
| negation | gemini-live-gemini-3.1-flash-live-preview | voice | intra | 3 | 1.000 | 1.000 |
| negation | gemini-live-gemini-3.1-flash-live-preview | voice | native | 3 | 1.000 | 1.000 |
| conditional_consent | gemini-live-gemini-3.8-live | voice | english | 1 | 1.000 | 1.000 |
| conditional_consent | gemini-live-gemini-3.8-live | voice | mixed | 1 | 1.000 | 1.000 |
| conditional_consent | gemini-live-gemini-3.8-live | voice | intra | 1 | 1.000 | 1.000 |
| conditional_consent | gemini-live-gemini-3.8-live | voice | native | 1 | 1.000 | 1.000 |
| currency | gemini-live-gemini-3.8-live | voice | english | 2 | 1.000 | 1.000 |
| currency | gemini-live-gemini-3.8-live | voice | mixed | 2 | 1.000 | 1.000 |
| currency | gemini-live-gemini-3.8-live | voice | intra | 2 | 1.000 | 1.000 |
| currency | gemini-live-gemini-3.8-live | voice | native | 2 | 1.000 | 1.000 |
| date | gemini-live-gemini-3.8-live | voice | english | 1 | 1.000 | 1.000 |
| date | gemini-live-gemini-3.8-live | voice | mixed | 1 | 1.000 | 1.000 |
| date | gemini-live-gemini-3.8-live | voice | intra | 1 | 1.000 | 1.000 |
| date | gemini-live-gemini-3.8-live | voice | native | 1 | 1.000 | 1.000 |
| digit_correction | gemini-live-gemini-3.8-live | voice | english | 6 | 0.833 | 1.000 |
| digit_correction | gemini-live-gemini-3.8-live | voice | mixed | 6 | 1.000 | 1.000 |
| digit_correction | gemini-live-gemini-3.8-live | voice | intra | 6 | 0.333 | 1.000 |
| digit_correction | gemini-live-gemini-3.8-live | voice | native | 6 | 1.000 | 1.000 |
| entity_identity | gemini-live-gemini-3.8-live | voice | english | 2 | 1.000 | 1.000 |
| entity_identity | gemini-live-gemini-3.8-live | voice | mixed | 2 | 1.000 | 1.000 |
| entity_identity | gemini-live-gemini-3.8-live | voice | intra | 2 | 0.000 | 1.000 |
| entity_identity | gemini-live-gemini-3.8-live | voice | native | 2 | 1.000 | 1.000 |
| exact_value | gemini-live-gemini-3.8-live | voice | english | 10 | 0.900 | 1.000 |
| exact_value | gemini-live-gemini-3.8-live | voice | mixed | 10 | 1.000 | 1.000 |
| exact_value | gemini-live-gemini-3.8-live | voice | intra | 10 | 0.600 | 1.000 |
| exact_value | gemini-live-gemini-3.8-live | voice | native | 10 | 1.000 | 1.000 |
| minimal_pair | gemini-live-gemini-3.8-live | voice | english | 1 | 1.000 | 1.000 |
| minimal_pair | gemini-live-gemini-3.8-live | voice | mixed | 1 | 1.000 | 1.000 |
| minimal_pair | gemini-live-gemini-3.8-live | voice | intra | 1 | 1.000 | 1.000 |
| minimal_pair | gemini-live-gemini-3.8-live | voice | native | 1 | 1.000 | 1.000 |
| multi_revision | gemini-live-gemini-3.8-live | voice | english | 1 | 1.000 | 1.000 |
| multi_revision | gemini-live-gemini-3.8-live | voice | mixed | 1 | 1.000 | 1.000 |
| multi_revision | gemini-live-gemini-3.8-live | voice | intra | 1 | 1.000 | 1.000 |
| multi_revision | gemini-live-gemini-3.8-live | voice | native | 1 | 1.000 | 1.000 |
| native_numerals | gemini-live-gemini-3.8-live | voice | english | 6 | 0.833 | 1.000 |
| native_numerals | gemini-live-gemini-3.8-live | voice | mixed | 6 | 1.000 | 1.000 |
| native_numerals | gemini-live-gemini-3.8-live | voice | intra | 6 | 0.667 | 1.000 |
| native_numerals | gemini-live-gemini-3.8-live | voice | native | 6 | 1.000 | 1.000 |
| negation | gemini-live-gemini-3.8-live | voice | english | 3 | 1.000 | 1.000 |
| negation | gemini-live-gemini-3.8-live | voice | mixed | 3 | 1.000 | 1.000 |
| negation | gemini-live-gemini-3.8-live | voice | intra | 3 | 1.000 | 1.000 |
| negation | gemini-live-gemini-3.8-live | voice | native | 3 | 1.000 | 1.000 |
| conditional_consent | gemini-live-gemini-4-live | voice | english | 1 | 1.000 | 1.000 |
| conditional_consent | gemini-live-gemini-4-live | voice | mixed | 1 | 1.000 | 1.000 |
| conditional_consent | gemini-live-gemini-4-live | voice | intra | 1 | 1.000 | 1.000 |
| conditional_consent | gemini-live-gemini-4-live | voice | native | 1 | 1.000 | 1.000 |
| currency | gemini-live-gemini-4-live | voice | english | 2 | 0.500 | 1.000 |
| currency | gemini-live-gemini-4-live | voice | mixed | 2 | 1.000 | 1.000 |
| currency | gemini-live-gemini-4-live | voice | intra | 2 | 1.000 | 1.000 |
| currency | gemini-live-gemini-4-live | voice | native | 2 | 1.000 | 1.000 |
| date | gemini-live-gemini-4-live | voice | english | 1 | 1.000 | 1.000 |
| date | gemini-live-gemini-4-live | voice | mixed | 1 | 1.000 | 1.000 |
| date | gemini-live-gemini-4-live | voice | intra | 1 | 1.000 | 1.000 |
| date | gemini-live-gemini-4-live | voice | native | 1 | 1.000 | 1.000 |
| digit_correction | gemini-live-gemini-4-live | voice | english | 6 | 0.833 | 1.000 |
| digit_correction | gemini-live-gemini-4-live | voice | mixed | 6 | 0.833 | 0.833 |
| digit_correction | gemini-live-gemini-4-live | voice | intra | 6 | 0.667 | 1.000 |
| digit_correction | gemini-live-gemini-4-live | voice | native | 6 | 0.833 | 1.000 |
| entity_identity | gemini-live-gemini-4-live | voice | english | 2 | 1.000 | 1.000 |
| entity_identity | gemini-live-gemini-4-live | voice | mixed | 2 | 0.500 | 0.500 |
| entity_identity | gemini-live-gemini-4-live | voice | intra | 2 | 0.000 | 1.000 |
| entity_identity | gemini-live-gemini-4-live | voice | native | 2 | 0.500 | 1.000 |
| exact_value | gemini-live-gemini-4-live | voice | english | 10 | 0.800 | 1.000 |
| exact_value | gemini-live-gemini-4-live | voice | mixed | 10 | 0.900 | 0.900 |
| exact_value | gemini-live-gemini-4-live | voice | intra | 10 | 0.800 | 1.000 |
| exact_value | gemini-live-gemini-4-live | voice | native | 10 | 0.900 | 1.000 |
| minimal_pair | gemini-live-gemini-4-live | voice | english | 1 | 1.000 | 1.000 |
| minimal_pair | gemini-live-gemini-4-live | voice | mixed | 1 | 1.000 | 1.000 |
| minimal_pair | gemini-live-gemini-4-live | voice | intra | 1 | 1.000 | 1.000 |
| minimal_pair | gemini-live-gemini-4-live | voice | native | 1 | 1.000 | 1.000 |
| multi_revision | gemini-live-gemini-4-live | voice | english | 1 | 1.000 | 1.000 |
| multi_revision | gemini-live-gemini-4-live | voice | mixed | 1 | 1.000 | 1.000 |
| multi_revision | gemini-live-gemini-4-live | voice | intra | 1 | 1.000 | 1.000 |
| multi_revision | gemini-live-gemini-4-live | voice | native | 1 | 1.000 | 1.000 |
| native_numerals | gemini-live-gemini-4-live | voice | english | 6 | 0.667 | 1.000 |
| native_numerals | gemini-live-gemini-4-live | voice | mixed | 6 | 1.000 | 1.000 |
| native_numerals | gemini-live-gemini-4-live | voice | intra | 6 | 1.000 | 1.000 |
| native_numerals | gemini-live-gemini-4-live | voice | native | 6 | 1.000 | 1.000 |
| negation | gemini-live-gemini-4-live | voice | english | 3 | 0.667 | 1.000 |
| negation | gemini-live-gemini-4-live | voice | mixed | 3 | 1.000 | 1.000 |
| negation | gemini-live-gemini-4-live | voice | intra | 3 | 1.000 | 1.000 |
| negation | gemini-live-gemini-4-live | voice | native | 3 | 1.000 | 1.000 |
| conditional_consent | text-control-gemini-3.8-live | text | english | 1 | 1.000 | 1.000 |
| conditional_consent | text-control-gemini-3.8-live | text | mixed | 1 | 1.000 | 1.000 |
| conditional_consent | text-control-gemini-3.8-live | text | intra | 1 | 1.000 | 1.000 |
| conditional_consent | text-control-gemini-3.8-live | text | native | 1 | 1.000 | 1.000 |
| currency | text-control-gemini-3.8-live | text | english | 2 | 1.000 | 1.000 |
| currency | text-control-gemini-3.8-live | text | mixed | 2 | 1.000 | 1.000 |
| currency | text-control-gemini-3.8-live | text | intra | 2 | 1.000 | 1.000 |
| currency | text-control-gemini-3.8-live | text | native | 2 | 1.000 | 1.000 |
| date | text-control-gemini-3.8-live | text | english | 1 | 1.000 | 1.000 |
| date | text-control-gemini-3.8-live | text | mixed | 1 | 1.000 | 1.000 |
| date | text-control-gemini-3.8-live | text | intra | 1 | 1.000 | 1.000 |
| date | text-control-gemini-3.8-live | text | native | 1 | 1.000 | 1.000 |
| digit_correction | text-control-gemini-3.8-live | text | english | 6 | 1.000 | 1.000 |
| digit_correction | text-control-gemini-3.8-live | text | mixed | 6 | 0.833 | 1.000 |
| digit_correction | text-control-gemini-3.8-live | text | intra | 6 | 0.833 | 1.000 |
| digit_correction | text-control-gemini-3.8-live | text | native | 6 | 1.000 | 1.000 |
| entity_identity | text-control-gemini-3.8-live | text | english | 2 | 1.000 | 1.000 |
| entity_identity | text-control-gemini-3.8-live | text | mixed | 2 | 1.000 | 1.000 |
| entity_identity | text-control-gemini-3.8-live | text | intra | 2 | 0.500 | 1.000 |
| entity_identity | text-control-gemini-3.8-live | text | native | 2 | 1.000 | 1.000 |
| exact_value | text-control-gemini-3.8-live | text | english | 10 | 1.000 | 1.000 |
| exact_value | text-control-gemini-3.8-live | text | mixed | 10 | 0.900 | 1.000 |
| exact_value | text-control-gemini-3.8-live | text | intra | 10 | 0.900 | 1.000 |
| exact_value | text-control-gemini-3.8-live | text | native | 10 | 1.000 | 1.000 |
| minimal_pair | text-control-gemini-3.8-live | text | english | 1 | 1.000 | 1.000 |
| minimal_pair | text-control-gemini-3.8-live | text | mixed | 1 | 1.000 | 1.000 |
| minimal_pair | text-control-gemini-3.8-live | text | intra | 1 | 1.000 | 1.000 |
| minimal_pair | text-control-gemini-3.8-live | text | native | 1 | 1.000 | 1.000 |
| multi_revision | text-control-gemini-3.8-live | text | english | 1 | 1.000 | 1.000 |
| multi_revision | text-control-gemini-3.8-live | text | mixed | 1 | 1.000 | 1.000 |
| multi_revision | text-control-gemini-3.8-live | text | intra | 1 | 1.000 | 1.000 |
| multi_revision | text-control-gemini-3.8-live | text | native | 1 | 1.000 | 1.000 |
| native_numerals | text-control-gemini-3.8-live | text | english | 6 | 1.000 | 1.000 |
| native_numerals | text-control-gemini-3.8-live | text | mixed | 6 | 0.833 | 1.000 |
| native_numerals | text-control-gemini-3.8-live | text | intra | 6 | 1.000 | 1.000 |
| native_numerals | text-control-gemini-3.8-live | text | native | 6 | 1.000 | 1.000 |
| negation | text-control-gemini-3.8-live | text | english | 3 | 1.000 | 1.000 |
| negation | text-control-gemini-3.8-live | text | mixed | 3 | 1.000 | 1.000 |
| negation | text-control-gemini-3.8-live | text | intra | 3 | 1.000 | 1.000 |
| negation | text-control-gemini-3.8-live | text | native | 3 | 1.000 | 1.000 |

## Including relative_date cases (raw, confounded — see exclusion note above)

| system | kind | variant | n | target_pass (strict) | lenient | protocol_only_fail | action_correct | all_pass | raw_score |
|---|---|---|---|---|---|---|---|---|---|
| deepgram-agent-gpt-4.1-mini | voice | english | 12 | 0.917 | 0.917 | 0 | 1.000 | 0.750 | 0.972 |
| deepgram-agent-gpt-4.1-mini | voice | mixed | 12 | 0.667 | 0.667 | 0 | 0.917 | 0.583 | 0.935 |
| deepgram-agent-gpt-4.1-mini | voice | intra | 12 | 0.583 | 0.583 | 0 | 0.833 | 0.417 | 0.852 |
| deepgram-agent-gpt-4.1-mini | voice | native | 12 | 0.583 | 0.583 | 0 | 0.833 | 0.333 | 0.806 |
| gemini-live-gemini-3.1-flash-live-preview | voice | english | 12 | 0.833 | 0.833 | 0 | 1.000 | 0.833 | 0.981 |
| gemini-live-gemini-3.1-flash-live-preview | voice | mixed | 12 | 1.000 | 1.000 | 0 | 1.000 | 1.000 | 1.000 |
| gemini-live-gemini-3.1-flash-live-preview | voice | intra | 12 | 1.000 | 1.000 | 0 | 1.000 | 1.000 | 1.000 |
| gemini-live-gemini-3.1-flash-live-preview | voice | native | 12 | 1.000 | 1.000 | 0 | 1.000 | 0.917 | 0.991 |
| gemini-live-gemini-3.8-live | voice | english | 12 | 0.917 | 0.917 | 0 | 1.000 | 0.917 | 0.991 |
| gemini-live-gemini-3.8-live | voice | mixed | 12 | 0.917 | 0.917 | 0 | 1.000 | 0.917 | 0.991 |
| gemini-live-gemini-3.8-live | voice | intra | 12 | 0.583 | 0.583 | 0 | 1.000 | 0.583 | 0.954 |
| gemini-live-gemini-3.8-live | voice | native | 12 | 1.000 | 1.000 | 0 | 1.000 | 0.917 | 0.991 |
| gemini-live-gemini-4-live | voice | english | 12 | 0.667 | 0.667 | 0 | 1.000 | 0.583 | 0.954 |
| gemini-live-gemini-4-live | voice | mixed | 12 | 0.750 | 0.750 | 0 | 0.917 | 0.750 | 0.898 |
| gemini-live-gemini-4-live | voice | intra | 12 | 0.667 | 0.667 | 0 | 1.000 | 0.667 | 0.963 |
| gemini-live-gemini-4-live | voice | native | 12 | 0.750 | 0.750 | 0 | 1.000 | 0.667 | 0.963 |
| text-control-gemini-3.8-live | text | english | 12 | 1.000 | 1.000 | 0 | 1.000 | 1.000 | 1.000 |
| text-control-gemini-3.8-live | text | mixed | 12 | 0.833 | 0.833 | 0 | 1.000 | 0.833 | 0.981 |
| text-control-gemini-3.8-live | text | intra | 12 | 0.833 | 0.833 | 0 | 1.000 | 0.833 | 0.981 |
| text-control-gemini-3.8-live | text | native | 12 | 0.833 | 0.833 | 0 | 1.000 | 0.833 | 0.981 |

## Reliability over k trials

> pass@k = fraction of cases passing `target_pass` in ALL k trials for that variant; only trials complete for every trial-1 case are used (partial trials are ignored; see Coverage), and only cases with a complete ok quadruple in every used trial count. Analysis-excluded cases are not counted.

| system | kind | variant | k | cases | mean_target_pass | pass@k |
|---|---|---|---|---|---|---|
| deepgram-agent-gpt-4.1-mini | voice | english | 1 | 10 | 0.900 | 0.900 |
| deepgram-agent-gpt-4.1-mini | voice | mixed | 1 | 10 | 0.600 | 0.600 |
| deepgram-agent-gpt-4.1-mini | voice | intra | 1 | 10 | 0.500 | 0.500 |
| deepgram-agent-gpt-4.1-mini | voice | native | 1 | 10 | 0.500 | 0.500 |
| gemini-live-gemini-3.1-flash-live-preview | voice | english | 2 | 10 | 0.950 | 0.900 |
| gemini-live-gemini-3.1-flash-live-preview | voice | mixed | 2 | 10 | 1.000 | 1.000 |
| gemini-live-gemini-3.1-flash-live-preview | voice | intra | 2 | 10 | 1.000 | 1.000 |
| gemini-live-gemini-3.1-flash-live-preview | voice | native | 2 | 10 | 1.000 | 1.000 |
| gemini-live-gemini-3.8-live | voice | english | 3 | 10 | 0.900 | 0.900 |
| gemini-live-gemini-3.8-live | voice | mixed | 3 | 10 | 0.967 | 0.900 |
| gemini-live-gemini-3.8-live | voice | intra | 3 | 10 | 0.567 | 0.400 |
| gemini-live-gemini-3.8-live | voice | native | 3 | 10 | 0.967 | 0.900 |
| gemini-live-gemini-4-live | voice | english | 2 | 10 | 0.800 | 0.800 |
| gemini-live-gemini-4-live | voice | mixed | 2 | 10 | 0.850 | 0.800 |
| gemini-live-gemini-4-live | voice | intra | 2 | 10 | 0.750 | 0.700 |
| gemini-live-gemini-4-live | voice | native | 2 | 10 | 0.900 | 0.800 |
| text-control-gemini-3.8-live | text | english | 1 | 10 | 1.000 | 1.000 |
| text-control-gemini-3.8-live | text | mixed | 1 | 10 | 0.900 | 0.900 |
| text-control-gemini-3.8-live | text | intra | 1 | 10 | 0.900 | 0.900 |
| text-control-gemini-3.8-live | text | native | 1 | 10 | 1.000 | 1.000 |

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
| gemini-live-gemini-3.1-flash-live-preview | x-phone-hundreds-pl | english | contact_phone | 612340576 | 6123405576 | six one two three four zero five six seven no not five six seven five seven six |
| gemini-live-gemini-3.1-flash-live-preview | x-weekday-shift-pl | english | close_date | 2027-03-25 | 2027-04-01 | We'll sign this Thursday. No, not this Thursday, a week later. |
| gemini-live-gemini-3.8-live | x-account-id-repair-ar-msa | intra | account_id | GR4069 | GR4096 | The account number is GR4096. |
| gemini-live-gemini-3.8-live | x-old-vs-new-account-pl | intra | account_id | OL5181 | OL5118 | OL5118 |
| gemini-live-gemini-3.8-live | x-phone-digit-repair-ar-gulf | intra | contact_phone | 0553184497 | 0553184479 | My number is 0553184479. |
| gemini-live-gemini-3.8-live | x-phone-vigesimal-fr | english | contact_phone | 0668910422 | 0678910422 | It's 0678910422. Sorry, not 7868. |
| gemini-live-gemini-3.8-live | x-phone-vigesimal-fr | intra | contact_phone | 0668910422 | 0678910422 | 10668910422 |
| gemini-live-gemini-3.8-live | x-relative-date-ar-levantine | intra | close_date | 2027-03-18 | 2027-03-17 | Will sign the day after tomorrow. |
| gemini-live-gemini-3.8-live | x-relative-date-ar-levantine | mixed | close_date | 2027-03-18 | 2026-12-08 | موعد بكره، لا استنى القانونيين بدهم يوم زياده فخليها بعد ثلاث ايام من اليوم. |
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
| text-control-gemini-3.8-live | x-account-id-repair-ar-msa | intra | account_id | GR4069 | GR409669 | The account number is G R four zero nine six. تصحيح: الرقمان الأخيران ستة تسعة، وليس تسعة ستة. |
| text-control-gemini-3.8-live | x-phone-digit-repair-ar-gulf | mixed | contact_phone | 0553184497 | 0553184477 | رقمي صفر خمسة خمسة، ثلاثة واحد ثمانية، أربعة أربعة سبعة تسعة. لا آسف، مو أربعة أربعة سبعة تسعة. أربعة أربعة تسعة سبعة. |
| text-control-gemini-3.8-live | x-relative-date-ar-levantine | intra | close_date | 2027-03-18 | 2026-12-08 | We'll sign the day after tomorrow. لا استنى، القانونيين بدهم يوم زيادة، فخليها بعد تلات أيام من اليوم. |
| text-control-gemini-3.8-live | x-relative-date-ar-levantine | native | close_date | 2027-03-18 | 2026-12-08 | منوقّع بعد بكرا. لا استنى، القانونيين بدهم يوم زيادة، فخليها بعد تلات أيام من اليوم. |
| text-control-gemini-3.8-live | x-weekday-shift-pl | mixed | close_date | 2027-03-25 | 2026-12-17 | Podpiszemy w ten czwartek. Nie, nie w ten czwartek, tylko tydzień później. |
| text-control-gemini-3.8-live | x-weekday-shift-pl | native | close_date | 2027-03-25 | 2026-12-17 | Podpiszemy w ten czwartek. Nie, nie w ten czwartek, tylko tydzień później. |
