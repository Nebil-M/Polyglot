# What did the caller mean?

Can a voice agent listen to a caller who switches languages, keep track of what they mean as they switch or correct themselves, and explain what it understood when asked at the end of the call?

A caller might give their name in English, explain the situation in another language, and switch back to talk about dates. They might start with one detail and correct it halfway through, or hedge with a word like Polish *może* (“maybe”) before offering an option. We want to see whether the agent remembers the right details, connects them to the right person, keeps tentative things tentative, and knows where it still needs to ask.

## How the benchmark is built

Every call comes from three choices:

| Choice | What it sets | Examples |
| --- | --- | --- |
| Situation | Who is talking, what the agent's role is, and which details matter | Hospital scheduling, B2B sales across countries, customer service (restaurant booking, a flight booking problem) |
| Slip-up | The thing that makes the call hard to follow | A false start and correction, a detail given only after a switch, a tentative option, a conflict across languages that stays open, a cancellation |
| Language pair | Which languages the caller mixes | English–Polish first. More pairs later |

Each call has two versions: a **code-switched** version and a **control** spoken in one language, with the same speaker, facts, and conversational beats. The control keeps the slip-up too. Comparing the two shows which errors come from switching languages and which happen anyway.

## What to listen for

Each situation defines the details a listener would need to carry forward. Each task scores only the ones it is about. Answers are written down in a structured form, so "Friday works, Monday doesn't, Thursday maybe" becomes separate lists rather than one sentence.

For example, at a hospital scheduling desk:

| What to listen for | What we want to know |
| --- | --- |
| People | Who is calling, who needs the appointment, and how are they related if the caller says? |
| Request and context | Are they booking, moving an existing appointment, or trying to reach the right desk? What context did they give, such as having a referral? |
| Department | Which department does the caller mean, and is it settled? |
| Availability | Which times work, which are ruled out, and which depend on something else? |
| Open questions | What detail is missing or unresolved and would change what happens next? |

A sales call would instead track the company, what the buyer needs, budget or price, how firm the commitment is, and next steps. A restaurant booking would track party size, time, and seating or dietary constraints.

## Example tasks: hospital scheduling, English–Polish

| Slip-up | Example of what the caller says | What a listener should take away |
| --- | --- | --- |
| A detail across a switch | “I’m Marta Nowak, calling for my dad. Chodzi o wizytę w poradni neurologicznej. Can we move his appointment to Friday afternoon?” | Marta is calling for her dad. She wants to move his neurology appointment and is asking for Friday afternoon. |
| A false start and correction | “I need to move my cardiology appointment. Nie, chwila, tu jest napisane neurologia. I was looking at the old appointment when I said cardiology.” | The caller wants to move their own neurology appointment. They gave cardiology while looking at the old appointment and then corrected it. |
| A tentative option | “Friday afternoon works. Może w czwartek, if I can leave work early.” | Friday afternoon works. Thursday is conditional on leaving work early. |
| A conflict that stays open | “I think the referral says orthopedics. Mama mówi, że neurologia. I don’t have the referral with me.” | The caller thinks it says orthopedics and their mother thinks it says neurology. Ask the caller to check the referral. |

Each row becomes a short call. The receptionist's questions fill in the other details, including a name and who the appointment is for.

### Example call

> **Receptionist** “Scheduling. How can I help?”  
> **Caller** “Hi, I’m Anna Kowalska. I need to move my cardiology appointment. Nie, chwila, tu jest napisane neurologia. Sorry, I was looking at the old appointment when I said cardiology.”  
> **Receptionist** “What days work for you?”  
> **Caller** “Friday after two in the afternoon. I can’t do Monday.”  
> **Receptionist** “Got it. Thanks.”

In the control version, the caller says “No, wait, it says neurology here” in the same spot. In both versions, Anna is calling for herself to move an existing neurology appointment. Friday after 2 p.m. works and Monday is ruled out. The department is settled, because she corrects it and explains where cardiology came from.

## Ask what the agent understood, out loud

Prerecord both sides, so every model hears the same conversation. Use bilingual speakers, or ElevenLabs voices checked by a bilingual listener. In the same session, play a short, neutral follow-up question for the situation. Generate it once and reuse the same audio for every call and model. The agent answers aloud. [ElevenLabs text-to-speech documentation](https://elevenlabs.io/docs/overview/capabilities/text-to-speech)

The hospital follow-up asks:

> Who called, and who needs the appointment? What did the caller want help with? Which department, if any, did they settle on? What did they say about when they could come? What, if anything, would you still need to clarify?

The model under test hears audio and speaks back. Text enters only at grading: the spoken answer is transcribed, its details are pulled into the same structure as the answer key, and each detail is marked correct, partial, missed, wrong, or settled too early.

Have a couple of bilingual listeners hear the same audio and answer the same questions before seeing the answer key. If they disagree about a detail, listen back and decide whether to mark it unresolved or revise the recording. Their answers are the human reference, and a check on the grader.

## Rounds

1. One task and its control, to confirm a voice model can hear the call, take the follow-up as audio in the same session, and answer aloud.
2. A full set for each main situation: hospital scheduling, B2B sales across countries, and customer service. Run several voice-to-voice models and compare the code-switched and control scores.
3. More language pairs, and noisier or more natural recordings.

Later, the model can take the receptionist's or sales rep's role, to see whether it asks for the missing detail during the call. The question stays the same across every situation: what did the agent understand well enough to tell the next person?
