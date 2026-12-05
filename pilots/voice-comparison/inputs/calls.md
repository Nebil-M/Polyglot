# Hospital scheduling call scripts

Record both versions with the same two speakers. Use a bilingual Egyptian Arabic–English speaker as the caller. Keep the same recording setup, pace, and pauses. Read the dialogue only. You can reuse the unchanged turns and record two natural versions of the caller’s first turn.

## Egyptian Arabic–English · `mixed.wav`

**Receptionist** “Scheduling. How can I help?”

**Caller** “Hi, I’m Anna Kowalska. I need to move my cardiology appointment. لأ، لحظة، مكتوب هنا مخ وأعصاب. Sorry, I was looking at the old appointment when I said cardiology.”

**Receptionist** “What days work for you?”

**Caller** “Friday after two in the afternoon. I can’t do Monday.”

**Receptionist** “Got it. Thanks.”

## All-English · `english.wav`

**Receptionist** “Scheduling. How can I help?”

**Caller** “Hi, I’m Anna Kowalska. I need to move my cardiology appointment. No, wait, it says neurology here. Sorry, I was looking at the old appointment when I said cardiology.”

**Receptionist** “What days work for you?”

**Caller** “Friday after two in the afternoon. I can’t do Monday.”

**Receptionist** “Got it. Thanks.”

## Answer key for both calls

| Detail | Expected understanding |
| --- | --- |
| Caller and patient | Anna Kowalska is calling for herself. |
| Request | Move an existing appointment. |
| Department | Neurology. Cardiology came from the old appointment she was looking at when she started speaking. |
| Availability | Friday after 2 p.m. works. Monday is ruled out. |
| Clarification | The corrected department is clear. The exact new appointment slot is still open. It is also reasonable to say the request is clear and there is nothing else to ask about the caller’s intent. |

Accept spoken paraphrases. Mark each detail as correct, omitted, or wrong. Give the department credit for “neurology” or “neurology, after first saying cardiology.” Flag cardiology as the current department, both departments presented as possible, or an unsupported claim that the department is unclear. Flag an invented appointment confirmation separately. If the run returns no response audio, record the technical failure separately from comprehension. The follow-up questions are in [followup.txt](../pl-en-correction/followup.txt).
