# What did the caller mean?

Can a voice agent listen to a bilingual caller, keep track of what they mean as they switch languages or correct themselves, and explain what it understood when asked at the end of the call?

A caller might give their name in English, explain the situation in Polish, and switch back to English to talk about dates. They might start with one department, correct it halfway through, or say *może* (“maybe”) before mentioning another day. We want to see whether the agent remembers the right details, connects them to the right person, and knows where it still needs to ask.

## Start with hospital scheduling

Start at a hospital scheduling desk, like the part of a phone menu that asks what you’re calling about. Have a caller and a receptionist talk for a few turns about booking, moving, or routing an appointment. Use fictional names and administrative requests. Start with English and Polish so we can use *może* and other natural switches in the first recordings.

For each call, write down the details a receptionist would need to carry forward.

| What to listen for | What we want to know |
| --- | --- |
| People | Who is calling, who needs the appointment, and how are they related if the caller says? |
| Request and context | Are they booking, moving an existing appointment, or trying to reach the right desk? What context did they give, such as having a referral or already having an appointment? |
| Department | Which department does the caller mean, and is it settled? |
| Availability | Which times work, which are ruled out, and which depend on something else? |
| Open questions | What detail is missing or unresolved and would change what the receptionist does next? |

## First four calls

| Task | Example of what the caller says | What a listener should take away |
| --- | --- | --- |
| Pick up a detail across a switch | “I’m Marta Nowak, calling for my dad. Chodzi o wizytę w poradni neurologicznej. Can we move his appointment to Friday afternoon?” | Marta is calling for her dad. She wants to move his neurology appointment and is asking for Friday afternoon. |
| Follow a false start and correction | “I need to move my cardiology appointment. Nie, chwila, tu jest napisane neurologia. I was looking at the old appointment when I said cardiology.” | The caller wants to move their own neurology appointment. They gave cardiology while looking at the old appointment and then corrected it. |
| Keep a tentative option tentative | “Friday afternoon works. Może w czwartek, if I can leave work early.” | Friday afternoon works. Thursday is conditional on leaving work early. |
| Recognize a conflict that stays open | “I think the referral says orthopedics. Mama mówi, że neurologia. I don’t have the referral with me.” | The caller thinks it says orthopedics and their mother thinks it says neurology. Ask the caller to verify the department on the referral. |

Build each row into a short call. Fill in the other relevant details across the receptionist’s questions, including a name and who the appointment is for. Give each call an English-only version with the same speaker, facts, and conversational beats. Keep the false start, the uncertainty, or the disagreement in the English version too. That gives us eight calls and a way to see which errors show up even when nobody switches languages.

### First call to record

> **Receptionist** “Scheduling. How can I help?”  
> **Caller** “Hi, I’m Anna Kowalska. I need to move my cardiology appointment. Nie, chwila, tu jest napisane neurologia. Sorry, I was looking at the old appointment when I said cardiology.”  
> **Receptionist** “What days work for you?”  
> **Caller** “Friday after two in the afternoon. I can’t do Monday.”  
> **Receptionist** “Got it. Thanks.”

For the English version, the caller says “No, wait, it says neurology here” in the same spot. In both versions, Anna is calling for herself to move an existing neurology appointment. Friday after 2 p.m. works and Monday is ruled out. The department is settled because she corrects it and explains where cardiology came from.

## Ask what the agent understood, out loud

For the first pass, prerecord both sides so every model hears the same conversation. Use a bilingual speaker for the caller. In the same session, play a short, neutral English follow-up recording. We can generate it once with ElevenLabs and reuse the same audio for every call and model. Have the agent answer aloud. [ElevenLabs text-to-speech documentation](https://elevenlabs.io/docs/overview/capabilities/text-to-speech)

> Who called, and who needs the appointment? What did the caller want help with? Which department, if any, did they settle on? What did they say about when they could come? What, if anything, would you still need to clarify?

Put the expected answers next to each call. Have a couple of bilingual listeners hear the same audio and answer the same questions before seeing our answers. If they disagree about a detail, listen back and decide whether to mark it as unresolved or revise the recording. This gives us an initial human reference for what the call actually conveyed.

## How small can the first round be?

Start with the correction call and its all-English counterpart. Confirm that a voice model can hear the call, take the follow-up as audio in the same session, and answer aloud. Once that works, try the eight calls on two models and listen for the specific details each one gets right, drops, or treats as settled too early. The first round can be reviewed by hand. We can decide how to score and scale it after seeing those responses.

The next version can put the model in the receptionist’s role and see whether it asks for the missing detail during the call. A restaurant booking is a good second setting for party size, timing, and seating constraints. A sales call can add team size, what the buyer needs, and whether they gave a firm budget or a rough price point. The same question carries across all three settings. What did the agent understand well enough to tell the next person?
