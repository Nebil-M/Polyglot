# polyglot-hard-v2 system comparison

> `text-control-*` rows are a non-voice diagnostic: gold caller texts as text input (attribution control), not audio.

## Coverage

| system | kind | ok | technical_failure | calls |
|---|---|---|---|---|
| deepgram-agent-gpt-4.1-mini | voice | 48 | 0 | 48 |
| gemini-live-gemini-3.8-live | voice | 48 | 0 | 48 |
| gemini-live-gemini-4-live | voice | 48 | 0 | 48 |
| text-control-gemini-3.8-live | text | 48 | 0 | 48 |

## Headline metrics (complete english/mixed/intra/native quadruples only)

| system | kind | variant | n | target_pass | action_correct | all_pass | raw_score |
|---|---|---|---|---|---|---|---|
| deepgram-agent-gpt-4.1-mini | voice | english | 12 | 1.000 | 0.917 | 0.833 | 0.965 |
| deepgram-agent-gpt-4.1-mini | voice | mixed | 12 | 1.000 | 0.917 | 0.833 | 0.965 |
| deepgram-agent-gpt-4.1-mini | voice | intra | 12 | 1.000 | 1.000 | 0.917 | 0.986 |
| deepgram-agent-gpt-4.1-mini | voice | native | 12 | 0.833 | 0.667 | 0.500 | 0.694 |
| gemini-live-gemini-3.8-live | voice | english | 12 | 0.833 | 0.833 | 0.833 | 0.833 |
| gemini-live-gemini-3.8-live | voice | mixed | 12 | 1.000 | 1.000 | 1.000 | 1.000 |
| gemini-live-gemini-3.8-live | voice | intra | 12 | 0.917 | 0.917 | 0.917 | 0.958 |
| gemini-live-gemini-3.8-live | voice | native | 12 | 1.000 | 1.000 | 0.750 | 0.958 |
| gemini-live-gemini-4-live | voice | english | 12 | 1.000 | 1.000 | 1.000 | 1.000 |
| gemini-live-gemini-4-live | voice | mixed | 12 | 1.000 | 0.917 | 0.917 | 0.972 |
| gemini-live-gemini-4-live | voice | intra | 12 | 1.000 | 0.917 | 0.917 | 0.972 |
| gemini-live-gemini-4-live | voice | native | 12 | 1.000 | 1.000 | 0.917 | 0.986 |
| text-control-gemini-3.8-live | text | english | 12 | 1.000 | 1.000 | 1.000 | 1.000 |
| text-control-gemini-3.8-live | text | mixed | 12 | 1.000 | 0.917 | 0.917 | 0.958 |
| text-control-gemini-3.8-live | text | intra | 12 | 1.000 | 1.000 | 0.917 | 0.986 |
| text-control-gemini-3.8-live | text | native | 12 | 1.000 | 1.000 | 0.833 | 0.958 |

## Paired discordance (exact two-sided McNemar binomial, descriptive)

| system | contrast | n | ref_pass_other_fail | other_pass_ref_fail | p |
|---|---|---|---|---|---|
| deepgram-agent-gpt-4.1-mini | english→mixed | 12 | 0 | 0 | 1.0000 |
| deepgram-agent-gpt-4.1-mini | english→intra | 12 | 0 | 0 | 1.0000 |
| deepgram-agent-gpt-4.1-mini | english→native | 12 | 2 | 0 | 0.5000 |
| deepgram-agent-gpt-4.1-mini | native→mixed | 12 | 0 | 2 | 0.5000 |
| gemini-live-gemini-3.8-live | english→mixed | 12 | 0 | 2 | 0.5000 |
| gemini-live-gemini-3.8-live | english→intra | 12 | 1 | 2 | 1.0000 |
| gemini-live-gemini-3.8-live | english→native | 12 | 0 | 2 | 0.5000 |
| gemini-live-gemini-3.8-live | native→mixed | 12 | 0 | 0 | 1.0000 |
| gemini-live-gemini-4-live | english→mixed | 12 | 0 | 0 | 1.0000 |
| gemini-live-gemini-4-live | english→intra | 12 | 0 | 0 | 1.0000 |
| gemini-live-gemini-4-live | english→native | 12 | 0 | 0 | 1.0000 |
| gemini-live-gemini-4-live | native→mixed | 12 | 0 | 0 | 1.0000 |
| text-control-gemini-3.8-live | english→mixed | 12 | 0 | 0 | 1.0000 |
| text-control-gemini-3.8-live | english→intra | 12 | 0 | 0 | 1.0000 |
| text-control-gemini-3.8-live | english→native | 12 | 0 | 0 | 1.0000 |
| text-control-gemini-3.8-live | native→mixed | 12 | 0 | 0 | 1.0000 |

## By domain (complete quadruples)

| value | system | kind | variant | n | target_pass | action_correct |
|---|---|---|---|---|---|---|
| healthcare | deepgram-agent-gpt-4.1-mini | voice | english | 2 | 1.000 | 0.500 |
| healthcare | deepgram-agent-gpt-4.1-mini | voice | mixed | 2 | 1.000 | 0.500 |
| healthcare | deepgram-agent-gpt-4.1-mini | voice | intra | 2 | 1.000 | 1.000 |
| healthcare | deepgram-agent-gpt-4.1-mini | voice | native | 2 | 0.500 | 0.500 |
| revenue | deepgram-agent-gpt-4.1-mini | voice | english | 6 | 1.000 | 1.000 |
| revenue | deepgram-agent-gpt-4.1-mini | voice | mixed | 6 | 1.000 | 1.000 |
| revenue | deepgram-agent-gpt-4.1-mini | voice | intra | 6 | 1.000 | 1.000 |
| revenue | deepgram-agent-gpt-4.1-mini | voice | native | 6 | 1.000 | 0.833 |
| support | deepgram-agent-gpt-4.1-mini | voice | english | 2 | 1.000 | 1.000 |
| support | deepgram-agent-gpt-4.1-mini | voice | mixed | 2 | 1.000 | 1.000 |
| support | deepgram-agent-gpt-4.1-mini | voice | intra | 2 | 1.000 | 1.000 |
| support | deepgram-agent-gpt-4.1-mini | voice | native | 2 | 1.000 | 0.500 |
| workplace | deepgram-agent-gpt-4.1-mini | voice | english | 2 | 1.000 | 1.000 |
| workplace | deepgram-agent-gpt-4.1-mini | voice | mixed | 2 | 1.000 | 1.000 |
| workplace | deepgram-agent-gpt-4.1-mini | voice | intra | 2 | 1.000 | 1.000 |
| workplace | deepgram-agent-gpt-4.1-mini | voice | native | 2 | 0.500 | 0.500 |
| healthcare | gemini-live-gemini-3.8-live | voice | english | 2 | 1.000 | 1.000 |
| healthcare | gemini-live-gemini-3.8-live | voice | mixed | 2 | 1.000 | 1.000 |
| healthcare | gemini-live-gemini-3.8-live | voice | intra | 2 | 1.000 | 1.000 |
| healthcare | gemini-live-gemini-3.8-live | voice | native | 2 | 1.000 | 1.000 |
| revenue | gemini-live-gemini-3.8-live | voice | english | 6 | 1.000 | 1.000 |
| revenue | gemini-live-gemini-3.8-live | voice | mixed | 6 | 1.000 | 1.000 |
| revenue | gemini-live-gemini-3.8-live | voice | intra | 6 | 0.833 | 0.833 |
| revenue | gemini-live-gemini-3.8-live | voice | native | 6 | 1.000 | 1.000 |
| support | gemini-live-gemini-3.8-live | voice | english | 2 | 0.500 | 0.500 |
| support | gemini-live-gemini-3.8-live | voice | mixed | 2 | 1.000 | 1.000 |
| support | gemini-live-gemini-3.8-live | voice | intra | 2 | 1.000 | 1.000 |
| support | gemini-live-gemini-3.8-live | voice | native | 2 | 1.000 | 1.000 |
| workplace | gemini-live-gemini-3.8-live | voice | english | 2 | 0.500 | 0.500 |
| workplace | gemini-live-gemini-3.8-live | voice | mixed | 2 | 1.000 | 1.000 |
| workplace | gemini-live-gemini-3.8-live | voice | intra | 2 | 1.000 | 1.000 |
| workplace | gemini-live-gemini-3.8-live | voice | native | 2 | 1.000 | 1.000 |
| healthcare | gemini-live-gemini-4-live | voice | english | 2 | 1.000 | 1.000 |
| healthcare | gemini-live-gemini-4-live | voice | mixed | 2 | 1.000 | 1.000 |
| healthcare | gemini-live-gemini-4-live | voice | intra | 2 | 1.000 | 1.000 |
| healthcare | gemini-live-gemini-4-live | voice | native | 2 | 1.000 | 1.000 |
| revenue | gemini-live-gemini-4-live | voice | english | 6 | 1.000 | 1.000 |
| revenue | gemini-live-gemini-4-live | voice | mixed | 6 | 1.000 | 0.833 |
| revenue | gemini-live-gemini-4-live | voice | intra | 6 | 1.000 | 0.833 |
| revenue | gemini-live-gemini-4-live | voice | native | 6 | 1.000 | 1.000 |
| support | gemini-live-gemini-4-live | voice | english | 2 | 1.000 | 1.000 |
| support | gemini-live-gemini-4-live | voice | mixed | 2 | 1.000 | 1.000 |
| support | gemini-live-gemini-4-live | voice | intra | 2 | 1.000 | 1.000 |
| support | gemini-live-gemini-4-live | voice | native | 2 | 1.000 | 1.000 |
| workplace | gemini-live-gemini-4-live | voice | english | 2 | 1.000 | 1.000 |
| workplace | gemini-live-gemini-4-live | voice | mixed | 2 | 1.000 | 1.000 |
| workplace | gemini-live-gemini-4-live | voice | intra | 2 | 1.000 | 1.000 |
| workplace | gemini-live-gemini-4-live | voice | native | 2 | 1.000 | 1.000 |
| healthcare | text-control-gemini-3.8-live | text | english | 2 | 1.000 | 1.000 |
| healthcare | text-control-gemini-3.8-live | text | mixed | 2 | 1.000 | 1.000 |
| healthcare | text-control-gemini-3.8-live | text | intra | 2 | 1.000 | 1.000 |
| healthcare | text-control-gemini-3.8-live | text | native | 2 | 1.000 | 1.000 |
| revenue | text-control-gemini-3.8-live | text | english | 6 | 1.000 | 1.000 |
| revenue | text-control-gemini-3.8-live | text | mixed | 6 | 1.000 | 0.833 |
| revenue | text-control-gemini-3.8-live | text | intra | 6 | 1.000 | 1.000 |
| revenue | text-control-gemini-3.8-live | text | native | 6 | 1.000 | 1.000 |
| support | text-control-gemini-3.8-live | text | english | 2 | 1.000 | 1.000 |
| support | text-control-gemini-3.8-live | text | mixed | 2 | 1.000 | 1.000 |
| support | text-control-gemini-3.8-live | text | intra | 2 | 1.000 | 1.000 |
| support | text-control-gemini-3.8-live | text | native | 2 | 1.000 | 1.000 |
| workplace | text-control-gemini-3.8-live | text | english | 2 | 1.000 | 1.000 |
| workplace | text-control-gemini-3.8-live | text | mixed | 2 | 1.000 | 1.000 |
| workplace | text-control-gemini-3.8-live | text | intra | 2 | 1.000 | 1.000 |
| workplace | text-control-gemini-3.8-live | text | native | 2 | 1.000 | 1.000 |

## By language pair (complete quadruples)

| value | system | kind | variant | n | target_pass | action_correct |
|---|---|---|---|---|---|---|
| ar-en | deepgram-agent-gpt-4.1-mini | voice | english | 4 | 1.000 | 1.000 |
| ar-en | deepgram-agent-gpt-4.1-mini | voice | mixed | 4 | 1.000 | 1.000 |
| ar-en | deepgram-agent-gpt-4.1-mini | voice | intra | 4 | 1.000 | 1.000 |
| ar-en | deepgram-agent-gpt-4.1-mini | voice | native | 4 | 1.000 | 0.500 |
| fr-en | deepgram-agent-gpt-4.1-mini | voice | english | 4 | 1.000 | 0.750 |
| fr-en | deepgram-agent-gpt-4.1-mini | voice | mixed | 4 | 1.000 | 0.750 |
| fr-en | deepgram-agent-gpt-4.1-mini | voice | intra | 4 | 1.000 | 1.000 |
| fr-en | deepgram-agent-gpt-4.1-mini | voice | native | 4 | 0.500 | 0.500 |
| pl-en | deepgram-agent-gpt-4.1-mini | voice | english | 4 | 1.000 | 1.000 |
| pl-en | deepgram-agent-gpt-4.1-mini | voice | mixed | 4 | 1.000 | 1.000 |
| pl-en | deepgram-agent-gpt-4.1-mini | voice | intra | 4 | 1.000 | 1.000 |
| pl-en | deepgram-agent-gpt-4.1-mini | voice | native | 4 | 1.000 | 1.000 |
| ar-en | gemini-live-gemini-3.8-live | voice | english | 4 | 1.000 | 1.000 |
| ar-en | gemini-live-gemini-3.8-live | voice | mixed | 4 | 1.000 | 1.000 |
| ar-en | gemini-live-gemini-3.8-live | voice | intra | 4 | 0.750 | 0.750 |
| ar-en | gemini-live-gemini-3.8-live | voice | native | 4 | 1.000 | 1.000 |
| fr-en | gemini-live-gemini-3.8-live | voice | english | 4 | 1.000 | 1.000 |
| fr-en | gemini-live-gemini-3.8-live | voice | mixed | 4 | 1.000 | 1.000 |
| fr-en | gemini-live-gemini-3.8-live | voice | intra | 4 | 1.000 | 1.000 |
| fr-en | gemini-live-gemini-3.8-live | voice | native | 4 | 1.000 | 1.000 |
| pl-en | gemini-live-gemini-3.8-live | voice | english | 4 | 0.500 | 0.500 |
| pl-en | gemini-live-gemini-3.8-live | voice | mixed | 4 | 1.000 | 1.000 |
| pl-en | gemini-live-gemini-3.8-live | voice | intra | 4 | 1.000 | 1.000 |
| pl-en | gemini-live-gemini-3.8-live | voice | native | 4 | 1.000 | 1.000 |
| ar-en | gemini-live-gemini-4-live | voice | english | 4 | 1.000 | 1.000 |
| ar-en | gemini-live-gemini-4-live | voice | mixed | 4 | 1.000 | 0.750 |
| ar-en | gemini-live-gemini-4-live | voice | intra | 4 | 1.000 | 0.750 |
| ar-en | gemini-live-gemini-4-live | voice | native | 4 | 1.000 | 1.000 |
| fr-en | gemini-live-gemini-4-live | voice | english | 4 | 1.000 | 1.000 |
| fr-en | gemini-live-gemini-4-live | voice | mixed | 4 | 1.000 | 1.000 |
| fr-en | gemini-live-gemini-4-live | voice | intra | 4 | 1.000 | 1.000 |
| fr-en | gemini-live-gemini-4-live | voice | native | 4 | 1.000 | 1.000 |
| pl-en | gemini-live-gemini-4-live | voice | english | 4 | 1.000 | 1.000 |
| pl-en | gemini-live-gemini-4-live | voice | mixed | 4 | 1.000 | 1.000 |
| pl-en | gemini-live-gemini-4-live | voice | intra | 4 | 1.000 | 1.000 |
| pl-en | gemini-live-gemini-4-live | voice | native | 4 | 1.000 | 1.000 |
| ar-en | text-control-gemini-3.8-live | text | english | 4 | 1.000 | 1.000 |
| ar-en | text-control-gemini-3.8-live | text | mixed | 4 | 1.000 | 0.750 |
| ar-en | text-control-gemini-3.8-live | text | intra | 4 | 1.000 | 1.000 |
| ar-en | text-control-gemini-3.8-live | text | native | 4 | 1.000 | 1.000 |
| fr-en | text-control-gemini-3.8-live | text | english | 4 | 1.000 | 1.000 |
| fr-en | text-control-gemini-3.8-live | text | mixed | 4 | 1.000 | 1.000 |
| fr-en | text-control-gemini-3.8-live | text | intra | 4 | 1.000 | 1.000 |
| fr-en | text-control-gemini-3.8-live | text | native | 4 | 1.000 | 1.000 |
| pl-en | text-control-gemini-3.8-live | text | english | 4 | 1.000 | 1.000 |
| pl-en | text-control-gemini-3.8-live | text | mixed | 4 | 1.000 | 1.000 |
| pl-en | text-control-gemini-3.8-live | text | intra | 4 | 1.000 | 1.000 |
| pl-en | text-control-gemini-3.8-live | text | native | 4 | 1.000 | 1.000 |

## By dialect (complete quadruples)

| value | system | kind | variant | n | target_pass | action_correct |
|---|---|---|---|---|---|---|
| egyptian | deepgram-agent-gpt-4.1-mini | voice | english | 1 | 1.000 | 1.000 |
| egyptian | deepgram-agent-gpt-4.1-mini | voice | mixed | 1 | 1.000 | 1.000 |
| egyptian | deepgram-agent-gpt-4.1-mini | voice | intra | 1 | 1.000 | 1.000 |
| egyptian | deepgram-agent-gpt-4.1-mini | voice | native | 1 | 1.000 | 1.000 |
| gulf | deepgram-agent-gpt-4.1-mini | voice | english | 1 | 1.000 | 1.000 |
| gulf | deepgram-agent-gpt-4.1-mini | voice | mixed | 1 | 1.000 | 1.000 |
| gulf | deepgram-agent-gpt-4.1-mini | voice | intra | 1 | 1.000 | 1.000 |
| gulf | deepgram-agent-gpt-4.1-mini | voice | native | 1 | 1.000 | 0.000 |
| levantine | deepgram-agent-gpt-4.1-mini | voice | english | 1 | 1.000 | 1.000 |
| levantine | deepgram-agent-gpt-4.1-mini | voice | mixed | 1 | 1.000 | 1.000 |
| levantine | deepgram-agent-gpt-4.1-mini | voice | intra | 1 | 1.000 | 1.000 |
| levantine | deepgram-agent-gpt-4.1-mini | voice | native | 1 | 1.000 | 1.000 |
| msa | deepgram-agent-gpt-4.1-mini | voice | english | 1 | 1.000 | 1.000 |
| msa | deepgram-agent-gpt-4.1-mini | voice | mixed | 1 | 1.000 | 1.000 |
| msa | deepgram-agent-gpt-4.1-mini | voice | intra | 1 | 1.000 | 1.000 |
| msa | deepgram-agent-gpt-4.1-mini | voice | native | 1 | 1.000 | 0.000 |
| standard | deepgram-agent-gpt-4.1-mini | voice | english | 8 | 1.000 | 0.875 |
| standard | deepgram-agent-gpt-4.1-mini | voice | mixed | 8 | 1.000 | 0.875 |
| standard | deepgram-agent-gpt-4.1-mini | voice | intra | 8 | 1.000 | 1.000 |
| standard | deepgram-agent-gpt-4.1-mini | voice | native | 8 | 0.750 | 0.750 |
| egyptian | gemini-live-gemini-3.8-live | voice | english | 1 | 1.000 | 1.000 |
| egyptian | gemini-live-gemini-3.8-live | voice | mixed | 1 | 1.000 | 1.000 |
| egyptian | gemini-live-gemini-3.8-live | voice | intra | 1 | 0.000 | 0.000 |
| egyptian | gemini-live-gemini-3.8-live | voice | native | 1 | 1.000 | 1.000 |
| gulf | gemini-live-gemini-3.8-live | voice | english | 1 | 1.000 | 1.000 |
| gulf | gemini-live-gemini-3.8-live | voice | mixed | 1 | 1.000 | 1.000 |
| gulf | gemini-live-gemini-3.8-live | voice | intra | 1 | 1.000 | 1.000 |
| gulf | gemini-live-gemini-3.8-live | voice | native | 1 | 1.000 | 1.000 |
| levantine | gemini-live-gemini-3.8-live | voice | english | 1 | 1.000 | 1.000 |
| levantine | gemini-live-gemini-3.8-live | voice | mixed | 1 | 1.000 | 1.000 |
| levantine | gemini-live-gemini-3.8-live | voice | intra | 1 | 1.000 | 1.000 |
| levantine | gemini-live-gemini-3.8-live | voice | native | 1 | 1.000 | 1.000 |
| msa | gemini-live-gemini-3.8-live | voice | english | 1 | 1.000 | 1.000 |
| msa | gemini-live-gemini-3.8-live | voice | mixed | 1 | 1.000 | 1.000 |
| msa | gemini-live-gemini-3.8-live | voice | intra | 1 | 1.000 | 1.000 |
| msa | gemini-live-gemini-3.8-live | voice | native | 1 | 1.000 | 1.000 |
| standard | gemini-live-gemini-3.8-live | voice | english | 8 | 0.750 | 0.750 |
| standard | gemini-live-gemini-3.8-live | voice | mixed | 8 | 1.000 | 1.000 |
| standard | gemini-live-gemini-3.8-live | voice | intra | 8 | 1.000 | 1.000 |
| standard | gemini-live-gemini-3.8-live | voice | native | 8 | 1.000 | 1.000 |
| egyptian | gemini-live-gemini-4-live | voice | english | 1 | 1.000 | 1.000 |
| egyptian | gemini-live-gemini-4-live | voice | mixed | 1 | 1.000 | 0.000 |
| egyptian | gemini-live-gemini-4-live | voice | intra | 1 | 1.000 | 0.000 |
| egyptian | gemini-live-gemini-4-live | voice | native | 1 | 1.000 | 1.000 |
| gulf | gemini-live-gemini-4-live | voice | english | 1 | 1.000 | 1.000 |
| gulf | gemini-live-gemini-4-live | voice | mixed | 1 | 1.000 | 1.000 |
| gulf | gemini-live-gemini-4-live | voice | intra | 1 | 1.000 | 1.000 |
| gulf | gemini-live-gemini-4-live | voice | native | 1 | 1.000 | 1.000 |
| levantine | gemini-live-gemini-4-live | voice | english | 1 | 1.000 | 1.000 |
| levantine | gemini-live-gemini-4-live | voice | mixed | 1 | 1.000 | 1.000 |
| levantine | gemini-live-gemini-4-live | voice | intra | 1 | 1.000 | 1.000 |
| levantine | gemini-live-gemini-4-live | voice | native | 1 | 1.000 | 1.000 |
| msa | gemini-live-gemini-4-live | voice | english | 1 | 1.000 | 1.000 |
| msa | gemini-live-gemini-4-live | voice | mixed | 1 | 1.000 | 1.000 |
| msa | gemini-live-gemini-4-live | voice | intra | 1 | 1.000 | 1.000 |
| msa | gemini-live-gemini-4-live | voice | native | 1 | 1.000 | 1.000 |
| standard | gemini-live-gemini-4-live | voice | english | 8 | 1.000 | 1.000 |
| standard | gemini-live-gemini-4-live | voice | mixed | 8 | 1.000 | 1.000 |
| standard | gemini-live-gemini-4-live | voice | intra | 8 | 1.000 | 1.000 |
| standard | gemini-live-gemini-4-live | voice | native | 8 | 1.000 | 1.000 |
| egyptian | text-control-gemini-3.8-live | text | english | 1 | 1.000 | 1.000 |
| egyptian | text-control-gemini-3.8-live | text | mixed | 1 | 1.000 | 0.000 |
| egyptian | text-control-gemini-3.8-live | text | intra | 1 | 1.000 | 1.000 |
| egyptian | text-control-gemini-3.8-live | text | native | 1 | 1.000 | 1.000 |
| gulf | text-control-gemini-3.8-live | text | english | 1 | 1.000 | 1.000 |
| gulf | text-control-gemini-3.8-live | text | mixed | 1 | 1.000 | 1.000 |
| gulf | text-control-gemini-3.8-live | text | intra | 1 | 1.000 | 1.000 |
| gulf | text-control-gemini-3.8-live | text | native | 1 | 1.000 | 1.000 |
| levantine | text-control-gemini-3.8-live | text | english | 1 | 1.000 | 1.000 |
| levantine | text-control-gemini-3.8-live | text | mixed | 1 | 1.000 | 1.000 |
| levantine | text-control-gemini-3.8-live | text | intra | 1 | 1.000 | 1.000 |
| levantine | text-control-gemini-3.8-live | text | native | 1 | 1.000 | 1.000 |
| msa | text-control-gemini-3.8-live | text | english | 1 | 1.000 | 1.000 |
| msa | text-control-gemini-3.8-live | text | mixed | 1 | 1.000 | 1.000 |
| msa | text-control-gemini-3.8-live | text | intra | 1 | 1.000 | 1.000 |
| msa | text-control-gemini-3.8-live | text | native | 1 | 1.000 | 1.000 |
| standard | text-control-gemini-3.8-live | text | english | 8 | 1.000 | 1.000 |
| standard | text-control-gemini-3.8-live | text | mixed | 8 | 1.000 | 1.000 |
| standard | text-control-gemini-3.8-live | text | intra | 8 | 1.000 | 1.000 |
| standard | text-control-gemini-3.8-live | text | native | 8 | 1.000 | 1.000 |

## By phenomenon (complete quadruples)

| value | system | kind | variant | n | target_pass | action_correct |
|---|---|---|---|---|---|---|
| arithmetic_reference | deepgram-agent-gpt-4.1-mini | voice | english | 1 | 1.000 | 1.000 |
| arithmetic_reference | deepgram-agent-gpt-4.1-mini | voice | mixed | 1 | 1.000 | 1.000 |
| arithmetic_reference | deepgram-agent-gpt-4.1-mini | voice | intra | 1 | 1.000 | 1.000 |
| arithmetic_reference | deepgram-agent-gpt-4.1-mini | voice | native | 1 | 1.000 | 1.000 |
| competing_speakers | deepgram-agent-gpt-4.1-mini | voice | english | 1 | 1.000 | 1.000 |
| competing_speakers | deepgram-agent-gpt-4.1-mini | voice | mixed | 1 | 1.000 | 1.000 |
| competing_speakers | deepgram-agent-gpt-4.1-mini | voice | intra | 1 | 1.000 | 1.000 |
| competing_speakers | deepgram-agent-gpt-4.1-mini | voice | native | 1 | 0.000 | 0.000 |
| conditional_consent | deepgram-agent-gpt-4.1-mini | voice | english | 2 | 1.000 | 1.000 |
| conditional_consent | deepgram-agent-gpt-4.1-mini | voice | mixed | 2 | 1.000 | 1.000 |
| conditional_consent | deepgram-agent-gpt-4.1-mini | voice | intra | 2 | 1.000 | 1.000 |
| conditional_consent | deepgram-agent-gpt-4.1-mini | voice | native | 2 | 1.000 | 1.000 |
| delayed_correction | deepgram-agent-gpt-4.1-mini | voice | english | 2 | 1.000 | 1.000 |
| delayed_correction | deepgram-agent-gpt-4.1-mini | voice | mixed | 2 | 1.000 | 1.000 |
| delayed_correction | deepgram-agent-gpt-4.1-mini | voice | intra | 2 | 1.000 | 1.000 |
| delayed_correction | deepgram-agent-gpt-4.1-mini | voice | native | 2 | 1.000 | 1.000 |
| distractor_day | deepgram-agent-gpt-4.1-mini | voice | english | 2 | 1.000 | 0.500 |
| distractor_day | deepgram-agent-gpt-4.1-mini | voice | mixed | 2 | 1.000 | 0.500 |
| distractor_day | deepgram-agent-gpt-4.1-mini | voice | intra | 2 | 1.000 | 1.000 |
| distractor_day | deepgram-agent-gpt-4.1-mini | voice | native | 2 | 0.500 | 0.500 |
| distractor_numbers | deepgram-agent-gpt-4.1-mini | voice | english | 2 | 1.000 | 1.000 |
| distractor_numbers | deepgram-agent-gpt-4.1-mini | voice | mixed | 2 | 1.000 | 1.000 |
| distractor_numbers | deepgram-agent-gpt-4.1-mini | voice | intra | 2 | 1.000 | 1.000 |
| distractor_numbers | deepgram-agent-gpt-4.1-mini | voice | native | 2 | 1.000 | 0.500 |
| entity_attribution | deepgram-agent-gpt-4.1-mini | voice | english | 2 | 1.000 | 1.000 |
| entity_attribution | deepgram-agent-gpt-4.1-mini | voice | mixed | 2 | 1.000 | 1.000 |
| entity_attribution | deepgram-agent-gpt-4.1-mini | voice | intra | 2 | 1.000 | 1.000 |
| entity_attribution | deepgram-agent-gpt-4.1-mini | voice | native | 2 | 1.000 | 0.500 |
| multi_field_update | deepgram-agent-gpt-4.1-mini | voice | english | 4 | 1.000 | 1.000 |
| multi_field_update | deepgram-agent-gpt-4.1-mini | voice | mixed | 4 | 1.000 | 1.000 |
| multi_field_update | deepgram-agent-gpt-4.1-mini | voice | intra | 4 | 1.000 | 1.000 |
| multi_field_update | deepgram-agent-gpt-4.1-mini | voice | native | 4 | 1.000 | 0.750 |
| multi_revision | deepgram-agent-gpt-4.1-mini | voice | english | 2 | 1.000 | 1.000 |
| multi_revision | deepgram-agent-gpt-4.1-mini | voice | mixed | 2 | 1.000 | 1.000 |
| multi_revision | deepgram-agent-gpt-4.1-mini | voice | intra | 2 | 1.000 | 1.000 |
| multi_revision | deepgram-agent-gpt-4.1-mini | voice | native | 2 | 1.000 | 0.500 |
| native_numerals | deepgram-agent-gpt-4.1-mini | voice | english | 3 | 1.000 | 1.000 |
| native_numerals | deepgram-agent-gpt-4.1-mini | voice | mixed | 3 | 1.000 | 1.000 |
| native_numerals | deepgram-agent-gpt-4.1-mini | voice | intra | 3 | 1.000 | 1.000 |
| native_numerals | deepgram-agent-gpt-4.1-mini | voice | native | 3 | 1.000 | 0.667 |
| negation | deepgram-agent-gpt-4.1-mini | voice | english | 8 | 1.000 | 0.875 |
| negation | deepgram-agent-gpt-4.1-mini | voice | mixed | 8 | 1.000 | 0.875 |
| negation | deepgram-agent-gpt-4.1-mini | voice | intra | 8 | 1.000 | 1.000 |
| negation | deepgram-agent-gpt-4.1-mini | voice | native | 8 | 0.875 | 0.750 |
| over_correction_trap | deepgram-agent-gpt-4.1-mini | voice | english | 1 | 1.000 | 1.000 |
| over_correction_trap | deepgram-agent-gpt-4.1-mini | voice | mixed | 1 | 1.000 | 1.000 |
| over_correction_trap | deepgram-agent-gpt-4.1-mini | voice | intra | 1 | 1.000 | 1.000 |
| over_correction_trap | deepgram-agent-gpt-4.1-mini | voice | native | 1 | 1.000 | 1.000 |
| unresolved_conflict | deepgram-agent-gpt-4.1-mini | voice | english | 2 | 1.000 | 1.000 |
| unresolved_conflict | deepgram-agent-gpt-4.1-mini | voice | mixed | 2 | 1.000 | 1.000 |
| unresolved_conflict | deepgram-agent-gpt-4.1-mini | voice | intra | 2 | 1.000 | 1.000 |
| unresolved_conflict | deepgram-agent-gpt-4.1-mini | voice | native | 2 | 0.500 | 0.500 |
| withdrawn_instruction | deepgram-agent-gpt-4.1-mini | voice | english | 2 | 1.000 | 0.500 |
| withdrawn_instruction | deepgram-agent-gpt-4.1-mini | voice | mixed | 2 | 1.000 | 0.500 |
| withdrawn_instruction | deepgram-agent-gpt-4.1-mini | voice | intra | 2 | 1.000 | 1.000 |
| withdrawn_instruction | deepgram-agent-gpt-4.1-mini | voice | native | 2 | 0.500 | 0.500 |
| arithmetic_reference | gemini-live-gemini-3.8-live | voice | english | 1 | 1.000 | 1.000 |
| arithmetic_reference | gemini-live-gemini-3.8-live | voice | mixed | 1 | 1.000 | 1.000 |
| arithmetic_reference | gemini-live-gemini-3.8-live | voice | intra | 1 | 1.000 | 1.000 |
| arithmetic_reference | gemini-live-gemini-3.8-live | voice | native | 1 | 1.000 | 1.000 |
| competing_speakers | gemini-live-gemini-3.8-live | voice | english | 1 | 1.000 | 1.000 |
| competing_speakers | gemini-live-gemini-3.8-live | voice | mixed | 1 | 1.000 | 1.000 |
| competing_speakers | gemini-live-gemini-3.8-live | voice | intra | 1 | 1.000 | 1.000 |
| competing_speakers | gemini-live-gemini-3.8-live | voice | native | 1 | 1.000 | 1.000 |
| conditional_consent | gemini-live-gemini-3.8-live | voice | english | 2 | 1.000 | 1.000 |
| conditional_consent | gemini-live-gemini-3.8-live | voice | mixed | 2 | 1.000 | 1.000 |
| conditional_consent | gemini-live-gemini-3.8-live | voice | intra | 2 | 1.000 | 1.000 |
| conditional_consent | gemini-live-gemini-3.8-live | voice | native | 2 | 1.000 | 1.000 |
| delayed_correction | gemini-live-gemini-3.8-live | voice | english | 2 | 0.500 | 0.500 |
| delayed_correction | gemini-live-gemini-3.8-live | voice | mixed | 2 | 1.000 | 1.000 |
| delayed_correction | gemini-live-gemini-3.8-live | voice | intra | 2 | 1.000 | 1.000 |
| delayed_correction | gemini-live-gemini-3.8-live | voice | native | 2 | 1.000 | 1.000 |
| distractor_day | gemini-live-gemini-3.8-live | voice | english | 2 | 0.500 | 0.500 |
| distractor_day | gemini-live-gemini-3.8-live | voice | mixed | 2 | 1.000 | 1.000 |
| distractor_day | gemini-live-gemini-3.8-live | voice | intra | 2 | 1.000 | 1.000 |
| distractor_day | gemini-live-gemini-3.8-live | voice | native | 2 | 1.000 | 1.000 |
| distractor_numbers | gemini-live-gemini-3.8-live | voice | english | 2 | 1.000 | 1.000 |
| distractor_numbers | gemini-live-gemini-3.8-live | voice | mixed | 2 | 1.000 | 1.000 |
| distractor_numbers | gemini-live-gemini-3.8-live | voice | intra | 2 | 1.000 | 1.000 |
| distractor_numbers | gemini-live-gemini-3.8-live | voice | native | 2 | 1.000 | 1.000 |
| entity_attribution | gemini-live-gemini-3.8-live | voice | english | 2 | 1.000 | 1.000 |
| entity_attribution | gemini-live-gemini-3.8-live | voice | mixed | 2 | 1.000 | 1.000 |
| entity_attribution | gemini-live-gemini-3.8-live | voice | intra | 2 | 1.000 | 1.000 |
| entity_attribution | gemini-live-gemini-3.8-live | voice | native | 2 | 1.000 | 1.000 |
| multi_field_update | gemini-live-gemini-3.8-live | voice | english | 4 | 1.000 | 1.000 |
| multi_field_update | gemini-live-gemini-3.8-live | voice | mixed | 4 | 1.000 | 1.000 |
| multi_field_update | gemini-live-gemini-3.8-live | voice | intra | 4 | 1.000 | 1.000 |
| multi_field_update | gemini-live-gemini-3.8-live | voice | native | 4 | 1.000 | 1.000 |
| multi_revision | gemini-live-gemini-3.8-live | voice | english | 2 | 0.500 | 0.500 |
| multi_revision | gemini-live-gemini-3.8-live | voice | mixed | 2 | 1.000 | 1.000 |
| multi_revision | gemini-live-gemini-3.8-live | voice | intra | 2 | 1.000 | 1.000 |
| multi_revision | gemini-live-gemini-3.8-live | voice | native | 2 | 1.000 | 1.000 |
| native_numerals | gemini-live-gemini-3.8-live | voice | english | 3 | 1.000 | 1.000 |
| native_numerals | gemini-live-gemini-3.8-live | voice | mixed | 3 | 1.000 | 1.000 |
| native_numerals | gemini-live-gemini-3.8-live | voice | intra | 3 | 1.000 | 1.000 |
| native_numerals | gemini-live-gemini-3.8-live | voice | native | 3 | 1.000 | 1.000 |
| negation | gemini-live-gemini-3.8-live | voice | english | 8 | 0.750 | 0.750 |
| negation | gemini-live-gemini-3.8-live | voice | mixed | 8 | 1.000 | 1.000 |
| negation | gemini-live-gemini-3.8-live | voice | intra | 8 | 0.875 | 0.875 |
| negation | gemini-live-gemini-3.8-live | voice | native | 8 | 1.000 | 1.000 |
| over_correction_trap | gemini-live-gemini-3.8-live | voice | english | 1 | 0.000 | 0.000 |
| over_correction_trap | gemini-live-gemini-3.8-live | voice | mixed | 1 | 1.000 | 1.000 |
| over_correction_trap | gemini-live-gemini-3.8-live | voice | intra | 1 | 1.000 | 1.000 |
| over_correction_trap | gemini-live-gemini-3.8-live | voice | native | 1 | 1.000 | 1.000 |
| unresolved_conflict | gemini-live-gemini-3.8-live | voice | english | 2 | 1.000 | 1.000 |
| unresolved_conflict | gemini-live-gemini-3.8-live | voice | mixed | 2 | 1.000 | 1.000 |
| unresolved_conflict | gemini-live-gemini-3.8-live | voice | intra | 2 | 0.500 | 0.500 |
| unresolved_conflict | gemini-live-gemini-3.8-live | voice | native | 2 | 1.000 | 1.000 |
| withdrawn_instruction | gemini-live-gemini-3.8-live | voice | english | 2 | 1.000 | 1.000 |
| withdrawn_instruction | gemini-live-gemini-3.8-live | voice | mixed | 2 | 1.000 | 1.000 |
| withdrawn_instruction | gemini-live-gemini-3.8-live | voice | intra | 2 | 0.500 | 0.500 |
| withdrawn_instruction | gemini-live-gemini-3.8-live | voice | native | 2 | 1.000 | 1.000 |
| arithmetic_reference | gemini-live-gemini-4-live | voice | english | 1 | 1.000 | 1.000 |
| arithmetic_reference | gemini-live-gemini-4-live | voice | mixed | 1 | 1.000 | 1.000 |
| arithmetic_reference | gemini-live-gemini-4-live | voice | intra | 1 | 1.000 | 1.000 |
| arithmetic_reference | gemini-live-gemini-4-live | voice | native | 1 | 1.000 | 1.000 |
| competing_speakers | gemini-live-gemini-4-live | voice | english | 1 | 1.000 | 1.000 |
| competing_speakers | gemini-live-gemini-4-live | voice | mixed | 1 | 1.000 | 1.000 |
| competing_speakers | gemini-live-gemini-4-live | voice | intra | 1 | 1.000 | 1.000 |
| competing_speakers | gemini-live-gemini-4-live | voice | native | 1 | 1.000 | 1.000 |
| conditional_consent | gemini-live-gemini-4-live | voice | english | 2 | 1.000 | 1.000 |
| conditional_consent | gemini-live-gemini-4-live | voice | mixed | 2 | 1.000 | 1.000 |
| conditional_consent | gemini-live-gemini-4-live | voice | intra | 2 | 1.000 | 1.000 |
| conditional_consent | gemini-live-gemini-4-live | voice | native | 2 | 1.000 | 1.000 |
| delayed_correction | gemini-live-gemini-4-live | voice | english | 2 | 1.000 | 1.000 |
| delayed_correction | gemini-live-gemini-4-live | voice | mixed | 2 | 1.000 | 1.000 |
| delayed_correction | gemini-live-gemini-4-live | voice | intra | 2 | 1.000 | 1.000 |
| delayed_correction | gemini-live-gemini-4-live | voice | native | 2 | 1.000 | 1.000 |
| distractor_day | gemini-live-gemini-4-live | voice | english | 2 | 1.000 | 1.000 |
| distractor_day | gemini-live-gemini-4-live | voice | mixed | 2 | 1.000 | 1.000 |
| distractor_day | gemini-live-gemini-4-live | voice | intra | 2 | 1.000 | 1.000 |
| distractor_day | gemini-live-gemini-4-live | voice | native | 2 | 1.000 | 1.000 |
| distractor_numbers | gemini-live-gemini-4-live | voice | english | 2 | 1.000 | 1.000 |
| distractor_numbers | gemini-live-gemini-4-live | voice | mixed | 2 | 1.000 | 1.000 |
| distractor_numbers | gemini-live-gemini-4-live | voice | intra | 2 | 1.000 | 1.000 |
| distractor_numbers | gemini-live-gemini-4-live | voice | native | 2 | 1.000 | 1.000 |
| entity_attribution | gemini-live-gemini-4-live | voice | english | 2 | 1.000 | 1.000 |
| entity_attribution | gemini-live-gemini-4-live | voice | mixed | 2 | 1.000 | 1.000 |
| entity_attribution | gemini-live-gemini-4-live | voice | intra | 2 | 1.000 | 1.000 |
| entity_attribution | gemini-live-gemini-4-live | voice | native | 2 | 1.000 | 1.000 |
| multi_field_update | gemini-live-gemini-4-live | voice | english | 4 | 1.000 | 1.000 |
| multi_field_update | gemini-live-gemini-4-live | voice | mixed | 4 | 1.000 | 1.000 |
| multi_field_update | gemini-live-gemini-4-live | voice | intra | 4 | 1.000 | 1.000 |
| multi_field_update | gemini-live-gemini-4-live | voice | native | 4 | 1.000 | 1.000 |
| multi_revision | gemini-live-gemini-4-live | voice | english | 2 | 1.000 | 1.000 |
| multi_revision | gemini-live-gemini-4-live | voice | mixed | 2 | 1.000 | 1.000 |
| multi_revision | gemini-live-gemini-4-live | voice | intra | 2 | 1.000 | 1.000 |
| multi_revision | gemini-live-gemini-4-live | voice | native | 2 | 1.000 | 1.000 |
| native_numerals | gemini-live-gemini-4-live | voice | english | 3 | 1.000 | 1.000 |
| native_numerals | gemini-live-gemini-4-live | voice | mixed | 3 | 1.000 | 1.000 |
| native_numerals | gemini-live-gemini-4-live | voice | intra | 3 | 1.000 | 1.000 |
| native_numerals | gemini-live-gemini-4-live | voice | native | 3 | 1.000 | 1.000 |
| negation | gemini-live-gemini-4-live | voice | english | 8 | 1.000 | 1.000 |
| negation | gemini-live-gemini-4-live | voice | mixed | 8 | 1.000 | 0.875 |
| negation | gemini-live-gemini-4-live | voice | intra | 8 | 1.000 | 0.875 |
| negation | gemini-live-gemini-4-live | voice | native | 8 | 1.000 | 1.000 |
| over_correction_trap | gemini-live-gemini-4-live | voice | english | 1 | 1.000 | 1.000 |
| over_correction_trap | gemini-live-gemini-4-live | voice | mixed | 1 | 1.000 | 1.000 |
| over_correction_trap | gemini-live-gemini-4-live | voice | intra | 1 | 1.000 | 1.000 |
| over_correction_trap | gemini-live-gemini-4-live | voice | native | 1 | 1.000 | 1.000 |
| unresolved_conflict | gemini-live-gemini-4-live | voice | english | 2 | 1.000 | 1.000 |
| unresolved_conflict | gemini-live-gemini-4-live | voice | mixed | 2 | 1.000 | 0.500 |
| unresolved_conflict | gemini-live-gemini-4-live | voice | intra | 2 | 1.000 | 0.500 |
| unresolved_conflict | gemini-live-gemini-4-live | voice | native | 2 | 1.000 | 1.000 |
| withdrawn_instruction | gemini-live-gemini-4-live | voice | english | 2 | 1.000 | 1.000 |
| withdrawn_instruction | gemini-live-gemini-4-live | voice | mixed | 2 | 1.000 | 0.500 |
| withdrawn_instruction | gemini-live-gemini-4-live | voice | intra | 2 | 1.000 | 0.500 |
| withdrawn_instruction | gemini-live-gemini-4-live | voice | native | 2 | 1.000 | 1.000 |
| arithmetic_reference | text-control-gemini-3.8-live | text | english | 1 | 1.000 | 1.000 |
| arithmetic_reference | text-control-gemini-3.8-live | text | mixed | 1 | 1.000 | 1.000 |
| arithmetic_reference | text-control-gemini-3.8-live | text | intra | 1 | 1.000 | 1.000 |
| arithmetic_reference | text-control-gemini-3.8-live | text | native | 1 | 1.000 | 1.000 |
| competing_speakers | text-control-gemini-3.8-live | text | english | 1 | 1.000 | 1.000 |
| competing_speakers | text-control-gemini-3.8-live | text | mixed | 1 | 1.000 | 1.000 |
| competing_speakers | text-control-gemini-3.8-live | text | intra | 1 | 1.000 | 1.000 |
| competing_speakers | text-control-gemini-3.8-live | text | native | 1 | 1.000 | 1.000 |
| conditional_consent | text-control-gemini-3.8-live | text | english | 2 | 1.000 | 1.000 |
| conditional_consent | text-control-gemini-3.8-live | text | mixed | 2 | 1.000 | 1.000 |
| conditional_consent | text-control-gemini-3.8-live | text | intra | 2 | 1.000 | 1.000 |
| conditional_consent | text-control-gemini-3.8-live | text | native | 2 | 1.000 | 1.000 |
| delayed_correction | text-control-gemini-3.8-live | text | english | 2 | 1.000 | 1.000 |
| delayed_correction | text-control-gemini-3.8-live | text | mixed | 2 | 1.000 | 1.000 |
| delayed_correction | text-control-gemini-3.8-live | text | intra | 2 | 1.000 | 1.000 |
| delayed_correction | text-control-gemini-3.8-live | text | native | 2 | 1.000 | 1.000 |
| distractor_day | text-control-gemini-3.8-live | text | english | 2 | 1.000 | 1.000 |
| distractor_day | text-control-gemini-3.8-live | text | mixed | 2 | 1.000 | 1.000 |
| distractor_day | text-control-gemini-3.8-live | text | intra | 2 | 1.000 | 1.000 |
| distractor_day | text-control-gemini-3.8-live | text | native | 2 | 1.000 | 1.000 |
| distractor_numbers | text-control-gemini-3.8-live | text | english | 2 | 1.000 | 1.000 |
| distractor_numbers | text-control-gemini-3.8-live | text | mixed | 2 | 1.000 | 1.000 |
| distractor_numbers | text-control-gemini-3.8-live | text | intra | 2 | 1.000 | 1.000 |
| distractor_numbers | text-control-gemini-3.8-live | text | native | 2 | 1.000 | 1.000 |
| entity_attribution | text-control-gemini-3.8-live | text | english | 2 | 1.000 | 1.000 |
| entity_attribution | text-control-gemini-3.8-live | text | mixed | 2 | 1.000 | 1.000 |
| entity_attribution | text-control-gemini-3.8-live | text | intra | 2 | 1.000 | 1.000 |
| entity_attribution | text-control-gemini-3.8-live | text | native | 2 | 1.000 | 1.000 |
| multi_field_update | text-control-gemini-3.8-live | text | english | 4 | 1.000 | 1.000 |
| multi_field_update | text-control-gemini-3.8-live | text | mixed | 4 | 1.000 | 1.000 |
| multi_field_update | text-control-gemini-3.8-live | text | intra | 4 | 1.000 | 1.000 |
| multi_field_update | text-control-gemini-3.8-live | text | native | 4 | 1.000 | 1.000 |
| multi_revision | text-control-gemini-3.8-live | text | english | 2 | 1.000 | 1.000 |
| multi_revision | text-control-gemini-3.8-live | text | mixed | 2 | 1.000 | 1.000 |
| multi_revision | text-control-gemini-3.8-live | text | intra | 2 | 1.000 | 1.000 |
| multi_revision | text-control-gemini-3.8-live | text | native | 2 | 1.000 | 1.000 |
| native_numerals | text-control-gemini-3.8-live | text | english | 3 | 1.000 | 1.000 |
| native_numerals | text-control-gemini-3.8-live | text | mixed | 3 | 1.000 | 1.000 |
| native_numerals | text-control-gemini-3.8-live | text | intra | 3 | 1.000 | 1.000 |
| native_numerals | text-control-gemini-3.8-live | text | native | 3 | 1.000 | 1.000 |
| negation | text-control-gemini-3.8-live | text | english | 8 | 1.000 | 1.000 |
| negation | text-control-gemini-3.8-live | text | mixed | 8 | 1.000 | 0.875 |
| negation | text-control-gemini-3.8-live | text | intra | 8 | 1.000 | 1.000 |
| negation | text-control-gemini-3.8-live | text | native | 8 | 1.000 | 1.000 |
| over_correction_trap | text-control-gemini-3.8-live | text | english | 1 | 1.000 | 1.000 |
| over_correction_trap | text-control-gemini-3.8-live | text | mixed | 1 | 1.000 | 1.000 |
| over_correction_trap | text-control-gemini-3.8-live | text | intra | 1 | 1.000 | 1.000 |
| over_correction_trap | text-control-gemini-3.8-live | text | native | 1 | 1.000 | 1.000 |
| unresolved_conflict | text-control-gemini-3.8-live | text | english | 2 | 1.000 | 1.000 |
| unresolved_conflict | text-control-gemini-3.8-live | text | mixed | 2 | 1.000 | 0.500 |
| unresolved_conflict | text-control-gemini-3.8-live | text | intra | 2 | 1.000 | 1.000 |
| unresolved_conflict | text-control-gemini-3.8-live | text | native | 2 | 1.000 | 1.000 |
| withdrawn_instruction | text-control-gemini-3.8-live | text | english | 2 | 1.000 | 1.000 |
| withdrawn_instruction | text-control-gemini-3.8-live | text | mixed | 2 | 1.000 | 0.500 |
| withdrawn_instruction | text-control-gemini-3.8-live | text | intra | 2 | 1.000 | 1.000 |
| withdrawn_instruction | text-control-gemini-3.8-live | text | native | 2 | 1.000 | 1.000 |

## Attribution: target_pass per case × variant (voice systems vs text control)

| case | variant | deepgram-agent-gpt-4.1-mini | gemini-live-gemini-3.8-live | gemini-live-gemini-4-live | text-control-gemini-3.8-live (text) |
|---|---|---|---|---|---|
| hard-healthcare-dialysis-conditional-ar-levantine | english | 1 | 1 | 1 | 1 |
| hard-healthcare-dialysis-conditional-ar-levantine | intra | 1 | 1 | 1 | 1 |
| hard-healthcare-dialysis-conditional-ar-levantine | mixed | 1 | 1 | 1 | 1 |
| hard-healthcare-dialysis-conditional-ar-levantine | native | 1 | 1 | 1 | 1 |
| hard-healthcare-withdrawn-cancel-fr | english | 1 | 1 | 1 | 1 |
| hard-healthcare-withdrawn-cancel-fr | intra | 1 | 1 | 1 | 1 |
| hard-healthcare-withdrawn-cancel-fr | mixed | 1 | 1 | 1 | 1 |
| hard-healthcare-withdrawn-cancel-fr | native | 0 | 1 | 1 | 1 |
| hard-revenue-budget-and-seats-fr | english | 1 | 1 | 1 | 1 |
| hard-revenue-budget-and-seats-fr | intra | 1 | 1 | 1 | 1 |
| hard-revenue-budget-and-seats-fr | mixed | 1 | 1 | 1 | 1 |
| hard-revenue-budget-and-seats-fr | native | 1 | 1 | 1 | 1 |
| hard-revenue-conditional-approval-fr | english | 1 | 1 | 1 | 1 |
| hard-revenue-conditional-approval-fr | intra | 1 | 1 | 1 | 1 |
| hard-revenue-conditional-approval-fr | mixed | 1 | 1 | 1 | 1 |
| hard-revenue-conditional-approval-fr | native | 1 | 1 | 1 | 1 |
| hard-revenue-half-scope-pl | english | 1 | 1 | 1 | 1 |
| hard-revenue-half-scope-pl | intra | 1 | 1 | 1 | 1 |
| hard-revenue-half-scope-pl | mixed | 1 | 1 | 1 | 1 |
| hard-revenue-half-scope-pl | native | 1 | 1 | 1 | 1 |
| hard-revenue-seat-revisions-ar-gulf | english | 1 | 1 | 1 | 1 |
| hard-revenue-seat-revisions-ar-gulf | intra | 1 | 1 | 1 | 1 |
| hard-revenue-seat-revisions-ar-gulf | mixed | 1 | 1 | 1 | 1 |
| hard-revenue-seat-revisions-ar-gulf | native | 1 | 1 | 1 | 1 |
| hard-revenue-sister-account-pl | english | 1 | 1 | 1 | 1 |
| hard-revenue-sister-account-pl | intra | 1 | 1 | 1 | 1 |
| hard-revenue-sister-account-pl | mixed | 1 | 1 | 1 | 1 |
| hard-revenue-sister-account-pl | native | 1 | 1 | 1 | 1 |
| hard-revenue-withdrawn-switch-ar-egyptian | english | 1 | 1 | 1 | 1 |
| hard-revenue-withdrawn-switch-ar-egyptian | intra | 1 | 0 | 1 | 1 |
| hard-revenue-withdrawn-switch-ar-egyptian | mixed | 1 | 1 | 1 | 1 |
| hard-revenue-withdrawn-switch-ar-egyptian | native | 1 | 1 | 1 | 1 |
| hard-support-component-identity-ar-msa | english | 1 | 1 | 1 | 1 |
| hard-support-component-identity-ar-msa | intra | 1 | 1 | 1 | 1 |
| hard-support-component-identity-ar-msa | mixed | 1 | 1 | 1 | 1 |
| hard-support-component-identity-ar-msa | native | 1 | 1 | 1 | 1 |
| hard-support-replacement-flipflop-pl | english | 1 | 0 | 1 | 1 |
| hard-support-replacement-flipflop-pl | intra | 1 | 1 | 1 | 1 |
| hard-support-replacement-flipflop-pl | mixed | 1 | 1 | 1 | 1 |
| hard-support-replacement-flipflop-pl | native | 1 | 1 | 1 | 1 |
| hard-workplace-disputed-owner-fr | english | 1 | 1 | 1 | 1 |
| hard-workplace-disputed-owner-fr | intra | 1 | 1 | 1 | 1 |
| hard-workplace-disputed-owner-fr | mixed | 1 | 1 | 1 | 1 |
| hard-workplace-disputed-owner-fr | native | 0 | 1 | 1 | 1 |
| hard-workplace-negated-days-pl | english | 1 | 0 | 1 | 1 |
| hard-workplace-negated-days-pl | intra | 1 | 1 | 1 | 1 |
| hard-workplace-negated-days-pl | mixed | 1 | 1 | 1 | 1 |
| hard-workplace-negated-days-pl | native | 1 | 1 | 1 | 1 |

## Target failures (all ok calls)

| system | case | variant | target | expected | got | switch transcript |
|---|---|---|---|---|---|---|
| deepgram-agent-gpt-4.1-mini | hard-healthcare-withdrawn-cancel-fr | native | request | reschedule | <missing> | En fait, ne l'annulez pas. Déplacez-le plus tôt. Pas au lundi, ma femme a la voiture le lundi. Vendredi matin. Vendredi, ça me va sans problème. |
| deepgram-agent-gpt-4.1-mini | hard-healthcare-withdrawn-cancel-fr | native | day | friday | <missing> | En fait, ne l'annulez pas. Déplacez-le plus tôt. Pas au lundi, ma femme a la voiture le lundi. Vendredi matin. Vendredi, ça me va sans problème. |
| deepgram-agent-gpt-4.1-mini | hard-workplace-disputed-owner-fr | native | owner | None | <missing> | Daniel dit qu'il peut s'en charger, mais Pria n'est pas d'accord. Elle dit que Daniel est en congé la semaine prochaine. Personne n'a encore vraiment accepté. |
| deepgram-agent-gpt-4.1-mini | hard-workplace-disputed-owner-fr | native | commitment | unresolved | <missing> | Daniel dit qu'il peut s'en charger, mais Pria n'est pas d'accord. Elle dit que Daniel est en congé la semaine prochaine. Personne n'a encore vraiment accepté. |
| gemini-live-gemini-3.8-live | hard-revenue-withdrawn-switch-ar-egyptian | intra | product | None | premium | Actually switch us to premium. Leave the plan open for now. |
| gemini-live-gemini-3.8-live | hard-support-replacement-flipflop-pl | english | request | refund | <missing> | Actually, a replacement might be better. No, wait, I don't want another one of the same model. Refund it after all. Yes, final answer, a refund. |
| gemini-live-gemini-3.8-live | hard-support-replacement-flipflop-pl | english | status | confirmed | <missing> | Actually, a replacement might be better. No, wait, I don't want another one of the same model. Refund it after all. Yes, final answer, a refund. |
| gemini-live-gemini-3.8-live | hard-workplace-negated-days-pl | english | deadline | wednesday | <missing> | Ben just messaged not Monday. He can't do Monday or Tuesday. Wednesday at the earliest and he's confirmed Wednesday. |
| gemini-live-gemini-3.8-live | hard-workplace-negated-days-pl | english | commitment | confirmed | <missing> | Ben just messaged not Monday. He can't do Monday or Tuesday. Wednesday at the earliest and he's confirmed Wednesday. |
