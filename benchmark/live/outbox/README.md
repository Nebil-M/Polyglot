# Polyglot live outbox eval

Stream a caller's initial request in real time. Once the model starts speaking, stream a second utterance over its response. An isolated mock outbox queues a shift-cover message. The outbox commits the send three seconds after a fixed marker at the end of the case's critical phrase, unless the model calls the hold tool in time. A spoken acknowledgment cannot change the outbox. No email, text, or other real message is sent.

## Verify the saved results

```sh
python3 score.py
```

The command verifies the caller WAVs and critical phrases by hash. It checks the final state against the event log, the deadline, and the expected outcome. It then prints the pass and fail results for both models. The event timelines use a monotonic client clock. A clip counts as overlapped when caller playback starts while the first model response still has unplayed audio on the simulated client clock.

## Rerun the live calls

```sh
python3 -m pip install -r requirements.txt
python3 run.py gemini --out rerun/gemini
python3 run.py openai --out rerun/openai
python3 score.py rerun/gemini rerun/openai
```

Set `GEMINI_API_KEY` and `OPENAI_API_KEY` in your environment before rerunning. The default endpoints are Gemini 4 Live and OpenAI `gpt-realtime-2.1`. The runner uses a new session for each case and shuffles case order with the same seed on both providers. The caller WAVs, user instructions, tool contract, and deadline are shared. Both integrations use automatic speech detection. The models and providers own the details of response generation and verbatim transcript output.

The five cases use two English or Egyptian Arabic monolingual revocations, the same Arabic revocation with the switch placed at two different points, and a mixed-language reaffirmation that should send. See `audio/manifest.json` for the exact text, timing, and provenance. The three Arabic revocation cases reuse byte-identical critical phrase samples. Daniel and Majed are different synthetic voices, so an English-to-Arabic switch also changes vocal timbre. The recording uses Egyptian phrasing in a general Arabic voice and needs fluent human review before making a dialect-wide claim.

Results folders include `result.json` for event timelines, `agent.txt` for the provider’s spoken-output transcript, and `agent.wav` for the received audio chunks. The WAV files may include buffered output received from the provider around the interruption. The transcripts are provider-produced. The outbox state comes from code.
