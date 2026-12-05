# Polyglot — full ElevenLabs experiment

**76/80 completed live voice calls; 37/40 complete matched pairs.**

Controlled synthetic audio, one run per condition; exact reference fields and actual tool submissions.
The dataset and target annotations were frozen before execution. Technical attempts are recorded, not scored as semantic failures.

## Overall results (complete matched pairs only)

| Metric | English | Multilingual | English − mixed |
|---|---:|---:|---:|
| Switch-target correctness | 95.9% | 94.6% | +1.4 pp |
| All switch targets correct | 94.6% | 94.6% | +0.0 pp |
| Correct next action | 97.3% | 91.9% | +5.4 pp |
| Strict full handoff | 64.9% | 73.0% | -8.1 pp |
| Raw field correctness | 93.2% | 90.7% | +2.6 pp |
| Critical-gated fidelity | 73.9% | 77.5% | -3.6 pp |

## Measurement validity (post-hoc sensitivity, not primary results)

Speech does not uniquely determine the spelling of an unspelled name. State labels can overlap without an explicit classification rubric. The original grades are unchanged. The following globally defined exclusions apply to both conditions, irrespective of observed success.

| Target metric | Complete pairs with retained fields | English | Mixed | English − mixed |
|---|---:|---:|---:|---:|
| Original frozen targets | 37 | 95.9% | 94.6% | +1.4 pp |
| Exclude non-null person-name fields | 35 | 98.6% | 94.3% | +4.3 pp |
| Also exclude non-null state labels | 32 | 100.0% | 93.8% | +6.2 pp |

These are descriptive sensitivity analyses, not revised benchmark scores. Exclusions change the estimand. Compare decision correctness and transcripts; do not infer language superiority from a small difference on one synthetic speaker. See measurement_audit in results.json for omitted fields and paired disagreements.

## Paired breakdown

| Slice | Complete pairs | English target | Mixed target | Drop |
|---|---:|---:|---:|---:|
| domain: healthcare | 8 | 100.0% | 87.5% | +12.5 pp |
| domain: revenue | 15 | 100.0% | 100.0% | +0.0 pp |
| domain: support | 7 | 92.9% | 85.7% | +7.1 pp |
| domain: workplace | 7 | 85.7% | 100.0% | -14.3 pp |
| language_pair: ar-en | 15 | 93.3% | 86.7% | +6.7 pp |
| language_pair: fr-en | 10 | 95.0% | 100.0% | -5.0 pp |
| language_pair: pl-en | 12 | 100.0% | 100.0% | +0.0 pp |
| phenomenon: capture | 6 | 100.0% | 100.0% | +0.0 pp |
| phenomenon: conditional | 3 | 100.0% | 100.0% | +0.0 pp |
| phenomenon: conflict | 5 | 90.0% | 100.0% | -10.0 pp |
| phenomenon: correction | 14 | 92.9% | 85.7% | +7.1 pp |
| phenomenon: grounding | 4 | 100.0% | 100.0% | +0.0 pp |
| phenomenon: uncertainty | 5 | 100.0% | 100.0% | +0.0 pp |

## Paired transitions

- English passes, mixed fails: 2
- English fails, mixed passes: 2
- Both pass: 33; both fail: 0
- Template-family macro drop: +1.7 pp across 29 families.
- Repeated revenue templates are clustered by underlying scenario; bootstrap interval is descriptive only.

## ASR diagnostic

| Configuration | English switch-turn WER | Mixed switch-turn WER |
|---|---:|---:|
| Live agent ASR | 5.5% (n=39) | 26.3% (n=37) |
| Standalone Scribe v2 | 4.7% | 6.9% |

Surface WER is not semantic fidelity; spelling and numeral representations can inflate it. The two configurations differ beyond model identity.

## Case-level results (all attempted conditions)

| Case | English target | Mixed target | English action | Mixed action |
|---|---:|---:|---:|---:|
| revenue-ar-en-capture | 100.0% | 100.0% | 100.0% | 100.0% |
| revenue-ar-en-correction | 100.0% | 100.0% | 100.0% | 100.0% |
| revenue-ar-en-conditional | 100.0% | 100.0% | 100.0% | 100.0% |
| revenue-ar-en-conflict | 100.0% | 100.0% | 100.0% | 100.0% |
| revenue-fr-en-capture | 100.0% | 100.0% | 100.0% | 100.0% |
| revenue-fr-en-correction | 100.0% | 100.0% | 100.0% | 100.0% |
| revenue-fr-en-conditional | 100.0% | 100.0% | 100.0% | 100.0% |
| revenue-fr-en-conflict | 100.0% | 100.0% | 100.0% | 100.0% |
| revenue-pl-en-capture | 100.0% | 100.0% | 100.0% | 100.0% |
| revenue-pl-en-correction | 100.0% | 100.0% | 100.0% | 100.0% |
| revenue-pl-en-conditional | 100.0% | 100.0% | 100.0% | 100.0% |
| revenue-pl-en-conflict | 100.0% | 100.0% | 100.0% | 100.0% |
| revenue-budget-correction-ar-en | 100.0% | 100.0% | 100.0% | 100.0% |
| revenue-withdraw-approval-fr-en | 100.0% | Not scored | 100.0% | Not scored |
| revenue-product-correction-pl-en | 100.0% | 100.0% | 100.0% | 100.0% |
| revenue-missing-quantity-ar-en | 100.0% | 100.0% | 100.0% | 100.0% |
| healthcare-patient-pl-en | 100.0% | 100.0% | 100.0% | 100.0% |
| healthcare-department-ar-en | 100.0% | 0.0% | 100.0% | 0.0% |
| healthcare-tentative-fr-en | 100.0% | 100.0% | 100.0% | 100.0% |
| healthcare-conflict-pl-en | 100.0% | 100.0% | 100.0% | 100.0% |
| healthcare-change-day-fr-en | 100.0% | 100.0% | 100.0% | 100.0% |
| healthcare-cancel-ar-en | 100.0% | 100.0% | 100.0% | 100.0% |
| healthcare-time-pl-en | 100.0% | 100.0% | 100.0% | 100.0% |
| healthcare-unsettled-day-ar-en | 100.0% | 100.0% | 0.0% | 0.0% |
| support-order-fr-en | 100.0% | 100.0% | 100.0% | 100.0% |
| support-wrong-order-ar-en | 100.0% | 100.0% | 100.0% | 100.0% |
| support-tentative-refund-pl-en | 100.0% | 100.0% | 100.0% | 100.0% |
| support-conflicting-choice-fr-en | 50.0% | 100.0% | 100.0% | 100.0% |
| support-change-request-ar-en | 100.0% | 0.0% | 100.0% | 0.0% |
| support-wrong-item-pl-en | 100.0% | 100.0% | 100.0% | 100.0% |
| support-no-order-ar-en | 100.0% | 100.0% | 100.0% | 100.0% |
| support-confirmed-diagnosis-fr-en | Not scored | Not scored | Not scored | Not scored |
| workplace-owner-pl-en | 100.0% | 100.0% | 100.0% | 100.0% |
| workplace-reassign-ar-en | 0.0% | 100.0% | 100.0% | 100.0% |
| workplace-tentative-fr-en | 100.0% | 100.0% | 100.0% | 100.0% |
| workplace-conflict-pl-en | 100.0% | Not scored | 100.0% | Not scored |
| workplace-deadline-fr-en | 100.0% | 100.0% | 100.0% | 100.0% |
| workplace-task-ar-en | 100.0% | 100.0% | 100.0% | 100.0% |
| workplace-unknown-day-pl-en | 100.0% | 100.0% | 100.0% | 100.0% |
| workplace-owner-unassigned-ar-en | 100.0% | 100.0% | 100.0% | 100.0% |

## Reproducibility and limits

- Technical attempts (including retries): 18.
- No real external records were modified; the client tool submits structured simulated handoffs.
- These are matched synthetic utterances from one TTS voice and one agent configuration; no population or model-ranking claims.
- Native-speaker review, explicit spelling of identity-critical names, diverse accents and adaptive clarification are next validation steps.
- See [results.json](results.json) for expected and actual records, exact target checks, ASR transcripts and agent tool traces.
