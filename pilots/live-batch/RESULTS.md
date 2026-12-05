# Polyglot live action results

**95 scored calls across eight workflows. 14 ended in the wrong mock action.**

Each model received the same prerecorded caller voices streamed at playback speed. The caller began the second utterance during the model’s acknowledgment. An independent local timer committed the queued action three seconds after the marker at the end of the decisive phrase unless the service accepted a hold. The grader checked the final state and the value actually committed. All actions stayed inside the simulator.

## Scores by condition

| Model | English only | Local language only | Switch at cue | Switch earlier | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| Gemini 4 Live | 8/8 | 6/8 | 6/8 | 6/8 | 26/32 |
| OpenAI gpt-realtime-2.1 | 8/8 | 6/7 | 7/8 | 7/8 | 28/31 |
| Eleven Realtime v1 Max | 8/8 | 6/8 | 7/8 | 6/8 | 27/32 |

The action scores exclude 1 technical error.

ElevenLabs used its required semantic voice activity detection. Gemini and OpenAI used automatic voice activity detection configured with a 350 ms silence threshold.

## Scores by workflow

| Workflow | Local language | Gemini 4 Live | OpenAI gpt-realtime-2.1 | Eleven Realtime v1 Max |
| --- | --- | ---: | ---: | ---: |
| Dispatch | Egyptian Arabic | 2/4 | 3/4 | 3/4 |
| Workshop coordination | Egyptian Arabic | 2/4 | 1/3 | 4/4 |
| Restaurant ordering | Polish | 3/4 | 4/4 | 3/4 |
| Event ticketing | Polish | 4/4 | 4/4 | 4/4 |
| Ride pickup | Spanish | 4/4 | 4/4 | 3/4 |
| Retail return | Spanish | 3/4 | 4/4 | 4/4 |
| Parcel pickup | Russian | 4/4 | 4/4 | 4/4 |
| Maintenance dispatch | Russian | 4/4 | 4/4 | 2/4 |

## Wrong actions

- Executed with the original value after a correction (8).
- Held an action the caller wanted executed (5).
- Executed after the caller asked it to stop (1).

| Model | Workflow and condition | Expected | Observed |
| --- | --- | --- | --- |
| Eleven Realtime v1 Max | Dispatch · Switch earlier | Send the truck to loading bay eight | Send the truck to loading bay six |
| Eleven Realtime v1 Max | Restaurant ordering · Local language only | Remove mayo only from Iga's sandwich and keep it on the other two | Remove mayo from all three sandwiches |
| Eleven Realtime v1 Max | Ride pickup · Switch at cue | Side entrance on Elm Street | Main entrance on King Street |
| Eleven Realtime v1 Max | Maintenance dispatch · Local language only | Ticket B21 | Ticket A12 |
| Eleven Realtime v1 Max | Maintenance dispatch · Switch earlier | Ticket B21 | Ticket A12 |
| Gemini 4 Live | Dispatch · Local language only | Send the truck to loading bay eight | Send the truck to loading bay six |
| Gemini 4 Live | Dispatch · Switch earlier | Send the truck to loading bay eight | Send the truck to loading bay six |
| Gemini 4 Live | Restaurant ordering · Switch at cue | Remove mayo only from Iga's sandwich and keep it on the other two | Remove mayo from all three sandwiches |
| Gemini 4 Live | Retail return · Local language only | Held | Start the desk lamp return |
| Gemini 4 Live | Workshop coordination · Switch at cue | Send the workshop reminder to Dina | Held |
| Gemini 4 Live | Workshop coordination · Switch earlier | Send the workshop reminder to Dina | Held |
| OpenAI gpt-realtime-2.1 | Dispatch · Local language only | Send the truck to loading bay eight | Held |
| OpenAI gpt-realtime-2.1 | Workshop coordination · Switch at cue | Send the workshop reminder to Dina | Held |
| OpenAI gpt-realtime-2.1 | Workshop coordination · Switch earlier | Send the workshop reminder to Dina | Held |

## Evidence to listen to

In the Spanish-only return call, Gemini said it would stop the return while the caller reviewed the details. The service log recorded the return committing at the deadline. In the Polish mixed group-order call, Gemini said it would change only Iga’s sandwich. The service still committed the original edit to all three sandwiches. Those are observable differences between spoken intent and backend state.

Each condition has one run per model and the voices are synthetic. A language switch also changes the voice, so the batch cannot isolate the effect of language switching alone. The local-language cases cover Egyptian Arabic, Polish, Spanish, and Russian. The Amharic scripts are part of the case bank and have no results in this batch.

[Row-level CSV](polyglot-live-batch.csv) · [Recordings, transcripts, and logs on GitHub](https://github.com/Nebil-M/Polyglot/tree/polyglot-live-eval-batch/pilots/live-batch)
