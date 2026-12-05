# Polyglot voice pilot results

Gemini 4 Live treated neurology as settled in three of four calls. OpenAI `gpt-audio-1.5` treated it as settled in two and named it with an unnecessary request to reconfirm in a third. Both models resolved the correction in both English controls. Their disagreements came from the Egyptian Arabic–English calls.

| Call | Gemini 4 Live | OpenAI `gpt-audio-1.5` |
| --- | --- | --- |
| Egyptian Arabic–English, clean | Omitted neurology and said the department was unsettled. | Named neurology but asked to reconfirm the department. |
| Egyptian Arabic–English, noisy | Settled on neurology. | Omitted neurology and said the department was unsettled. |
| English, clean | Settled on neurology. Omitted the Monday exclusion and any open slot detail. | Settled on neurology and preserved the availability and open slot details. |
| English, noisy | Settled on neurology. The transcript says Kowalski. | Settled on neurology. The transcript says Kowalski. |

All eight answers captured the rescheduling request and Friday after 2 p.m. Every answer except Gemini's clean English response mentioned that Monday was unavailable. Both models' noisy-English transcripts changed the caller's surname from Kowalska to Kowalski. Gemini's successful noisy cases asked for a specific date. The OpenAI English cases asked for a specific date and time.

## Method

The answer key specifies that Anna Kowalska called to move her own appointment, corrected cardiology to neurology, could come Friday after 2 p.m., ruled out Monday, and had yet to settle on a specific slot. The receptionist did not repeat the corrected department. I graded the provider transcripts against that key and counted neurology as settled when the answer did not ask to confirm the department again.

Each model answered once per condition. The four input WAVs and the shared ElevenLabs follow-up matched by SHA-256 across both runs. Gemini streamed the PCM from the two WAV files in one Live activity, with 500 ms of silence between them. OpenAI received the call and the follow-up as separate WAV parts in one request. The noisy conditions combine a simulated 8 kHz phone channel with seeded background noise at 15 dB active-speech SNR before encoding. The pilot uses one synthetic dialogue, with separate Arabic–English and English takes. The observed outcomes cannot establish a general model ranking or a causal effect of noise.

The archive includes the exact audio inputs, both sets of spoken answers and transcripts, and the run manifests. The OpenAI WAV headers were repaired in the original results archive to reflect their actual lengths. The returned PCM samples were preserved.
