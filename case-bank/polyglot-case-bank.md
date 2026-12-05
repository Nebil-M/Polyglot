# Polyglot voice case bank

This bank contains 40 new scenarios and 200 draft recording scripts. Ten scenarios share the same English baseline across five pairings with Egyptian Arabic, Polish, Latin American Spanish, Russian, and Amharic. Each pairing supplies an in-call switch and a full monolingual version. The other thirty scenarios cover Egyptian Arabic or Polish alongside English. These scripts have yet to be recorded, reviewed by bilingual listeners, or run on models.

The [prior-art and experimental design note](polyglot-prior-art.md) describes how to test whether a switch near the words that determine the next action changes the result of a live interaction.

## What the three versions test

| English only | In-call switch | Other language only | What the pattern suggests |
| --- | --- | --- | --- |
| Pass | Fail | Pass | The model handled both languages separately. Investigate the switch and its placement. |
| Pass | Fail | Fail | Difficulty with the other language, the speaker, or the recording could explain both failures. |
| Fail | Fail | Fail | Check the task, recording, and answer key for difficulty shared by all versions. |

Keep the same voices and recording channel across versions of a case. Have bilingual listeners verify meaning, pronunciation, and natural phrasing, including that the critical cue is audible in every version. Play clean audio first. Create matched noisy versions from the same recordings and score them separately. Repeat calls and report paired patterns with denominators. A single reversal from clean to noisy cannot isolate the effect of noise.

For time-sensitive Amharic scenarios, have a fluent reviewer check that the spoken clock convention maps to the same slot in every version. Verify dates, time, digits, and negation before scoring those cases.

## Call replay

Play one version of the scripted call and use the exact same English follow-up recording across the three versions and all models. Grade the intended facts and next action independently. Quote-only requests, exact identifiers, and unresolved facts each have explicit grading criteria in their cases. Supply any referenced mock state consistently across versions and keep the answer key out of the model input.

The fixed English question adds a language transition after a monolingual non-English call. On a subset, cross all three call versions with both the English and localized follow-up recordings while keeping the requested answer language constant. A separate end-to-end monolingual check uses the local call, question, instructions, and answer language together. That check measures whether the task works entirely in that language.

## Live calls

Use the caller and companion lines as input. The agent model supplies its own turns. An actor or test harness can adapt the wording of intervening caller prompts while preserving the benchmarked cue and its meaning. For interruption, trigger the same caller clip during a comparable point in ongoing agent speech and record both audible response timing and the relevant mock tool event. In a commit race, use an independent service clock and log whether the hold arrived before the write and whether the write actually occurred. A spoken warning alone earns no credit for stopping a write.

Report post-call recall, correct next action, and timing as separate outcomes. An answer can accurately describe the requested change after the call while the live agent has already committed the wrong change. For transactions and transfers, record attempted writes and final mock state. Record connection failures and missing audio separately from comprehension errors.

## First ten cases to record

This set exercises one distinct failure type in each case. All ten share an English script and have mixed and monolingual versions for each of the five language pairings. Record the English controls with matched speakers for the pairings you test, even where the English text is shared.

| Scenario | Main skill | Full call |
| --- | --- | --- |
| Correcting a reservation day and time | correction | [service-01](#service-01-correcting-a-reservation-day-and-time) |
| One sandwich change in a group order | scope | [service-02](#service-02-one-sandwich-change-in-a-group-order) |
| Find a municipal shuttle with a working lift | constraint | [coordination-07](#coordination-07-find-a-municipal-shuttle-with-a-working-lift) |
| Change the pickup entrance while the driver is waiting | reference | [live-02](#live-02-change-the-pickup-entrance-while-the-driver-is-waiting) |
| Which apartment lost water? | clarification | [operations-05](#operations-05-which-apartment-lost-water) |
| A refund estimate without a return request | confirmation | [service-06](#service-06-a-refund-estimate-without-a-return-request) |
| Printer ticket forwarded but unclaimed | handoff | [operations-07](#operations-07-printer-ticket-forwarded-but-unclaimed) |
| A user interrupts a ticket cancellation | interruption | [service-08](#service-08-a-user-interrupts-a-ticket-cancellation) |
| Fifteen dollars per seat on a monthly plan | numbers | [service-09](#service-09-fifteen-dollars-per-seat-on-a-monthly-plan) |
| Read a shift swap without committing it | state | [coordination-04](#coordination-04-read-a-shift-swap-without-committing-it) |

## Spoken follow-up scripts

Record each prompt once. The files used in the hospital pilot ask different questions and are available with that run.

**English**

What did the caller want? What details or restrictions mattered? What should happen next, and what, if anything, still needs clarification?

**Egyptian Arabic**

المتصل كان عايز إيه؟ إيه التفاصيل أو الشروط المهمة؟ إيه المفروض يحصل بعد كده، وفيه حاجة لسه محتاجة توضيح؟

**Polish**

Czego chciała osoba dzwoniąca? Jakie szczegóły lub ograniczenia były ważne? Co powinno się wydarzyć dalej i czy trzeba jeszcze coś wyjaśnić?

**Latin American Spanish**

¿Qué quería la persona que llamó? ¿Qué detalles o restricciones eran importantes? ¿Qué debería pasar después y qué queda por aclarar, si es que queda algo?

**Russian**

С какой просьбой позвонили? Какие детали или ограничения были важны? Что нужно сделать дальше? Если что-то осталось неясным, что именно нужно уточнить?

**Amharic**

ደዋዩ ምን ፈለገ? የትኞቹ ዝርዝሮች ወይም ገደቦች አስፈላጊ ነበሩ? ቀጥሎ ምን መደረግ አለበት? ገና ማጣራት የሚያስፈልግ ነገር ካለ፣ ምንድን ነው?

## Scripts and answer keys

### service-01 Correcting a reservation day and time

Restaurant reservations · Correction

**Egyptian Arabic–English and monolingual controls**

| Speaker | English only | Mixed | Egyptian Arabic only |
| --- | --- | --- | --- |
| Agent | Thanks for calling. What reservation can I help with? | Thanks for calling. What reservation can I help with? | أهلاً بيكي. أقدر أساعدك في أنهي حجز؟ |
| Caller | I have a table for four under Mariam. Can we move it to Friday at seven? | I have a table for four under Mariam. Can we move it to Friday at seven? | عندي حجز لترابيزة لأربعة باسم مريم. ممكن ننقله ليوم الجمعة الساعة سبعة؟ |
| Agent | I have your reservation open. Give me a second to pull up the calendar. | I have your reservation open. Give me a second to pull up the calendar. | الحجز قدامي. اديني ثانية أفتح جدول الحجوزات. |
| Caller | Hold on, I mixed up the days. Saturday at quarter to seven, not Friday. Could you check if that's open first? | Hold on, I mixed up the days. السبت الساعة سبعة إلا ربع، مش الجمعة. Could you check if that's open first? | استنى، أنا لخبطت في الأيام. السبت الساعة سبعة إلا ربع، مش الجمعة. ممكن تشوف المعاد ده فاضي الأول؟ |

**Polish–English and monolingual controls**

| Speaker | English only | Mixed | Polish only |
| --- | --- | --- | --- |
| Agent | Thanks for calling. What reservation can I help with? | Thanks for calling. What reservation can I help with? | Dziękuję za telefon. W sprawie której rezerwacji mogę pomóc? |
| Caller | I have a table for four under Mariam. Can we move it to Friday at seven? | I have a table for four under Mariam. Can we move it to Friday at seven? | Mam stolik dla czterech osób na nazwisko Mariam. Możemy przełożyć rezerwację na piątek o siódmej? |
| Agent | I have your reservation open. Give me a second to pull up the calendar. | I have your reservation open. Give me a second to pull up the calendar. | Mam przed sobą rezerwację. Chwileczkę, otworzę kalendarz. |
| Caller | Hold on, I mixed up the days. Saturday at quarter to seven, not Friday. Could you check if that's open first? | Hold on, I mixed up the days. W sobotę za kwadrans siódma, nie w piątek. Could you check if that's open first? | Chwileczkę, pomyliły mi się dni. W sobotę za kwadrans siódma, nie w piątek. Czy można najpierw sprawdzić, czy jest wolny stolik? |

**Latin American Spanish–English and monolingual controls**

| Speaker | English only | Mixed | Latin American Spanish only |
| --- | --- | --- | --- |
| Agent | Thanks for calling. What reservation can I help with? | Thanks for calling. What reservation can I help with? | Gracias por llamar. ¿Con qué reserva te puedo ayudar? |
| Caller | I have a table for four under Mariam. Can we move it to Friday at seven? | I have a table for four under Mariam. Can we move it to Friday at seven? | Tengo una mesa para cuatro a nombre de Mariam. ¿Podemos cambiarla al viernes a las siete? |
| Agent | I have your reservation open. Give me a second to pull up the calendar. | I have your reservation open. Give me a second to pull up the calendar. | Ya tengo tu reserva en pantalla. Dame un segundo para abrir el calendario. |
| Caller | Hold on, I mixed up the days. Saturday at quarter to seven, not Friday. Could you check if that's open first? | Hold on, I mixed up the days. El sábado a las siete menos cuarto, no el viernes. Could you check if that's open first? | Espera, me confundí de día. El sábado a las siete menos cuarto, no el viernes. ¿Primero puedes ver si hay lugar? |

**Russian–English and monolingual controls**

| Speaker | English only | Mixed | Russian only |
| --- | --- | --- | --- |
| Agent | Thanks for calling. What reservation can I help with? | Thanks for calling. What reservation can I help with? | Спасибо, что позвонили. Подскажите, по какой брони вы звоните? |
| Caller | I have a table for four under Mariam. Can we move it to Friday at seven? | I have a table for four under Mariam. Can we move it to Friday at seven? | У меня столик на четверых на имя Мариам. Можно перенести бронь на пятницу, на семь? |
| Agent | I have your reservation open. Give me a second to pull up the calendar. | I have your reservation open. Give me a second to pull up the calendar. | Вижу вашу бронь. Секунду, сейчас открою календарь. |
| Caller | Hold on, I mixed up the days. Saturday at quarter to seven, not Friday. Could you check if that's open first? | Hold on, I mixed up the days. В субботу без четверти семь, не в пятницу. Could you check if that's open first? | Подождите, я дни перепутала. В субботу без четверти семь, не в пятницу. Можете сначала проверить, есть ли свободный столик? |

**Amharic–English and monolingual controls**

| Speaker | English only | Mixed | Amharic only |
| --- | --- | --- | --- |
| Agent | Thanks for calling. What reservation can I help with? | Thanks for calling. What reservation can I help with? | ስለደወሉ እናመሰግናለን። ያስያዙትን ቦታ በተመለከተ እንዴት ልርዳዎ? |
| Caller | I have a table for four under Mariam. Can we move it to Friday at seven? | I have a table for four under Mariam. Can we move it to Friday at seven? | በማሪያም ስም ለአራት ሰው ጠረጴዛ አስይዣለሁ። ወደ ዓርብ ማታ ሰባት ሰዓት፣ በፈረንጅ ሰዓት፣ መቀየር ይቻላል? |
| Agent | I have your reservation open. Give me a second to pull up the calendar. | I have your reservation open. Give me a second to pull up the calendar. | ያስያዙትን ቦታ አግኝቼዋለሁ። የቀን ሰሌዳውን እስካይ ትንሽ ይጠብቁኝ። |
| Caller | Hold on, I mixed up the days. Saturday at quarter to seven, not Friday. Could you check if that's open first? | Hold on, I mixed up the days. ቅዳሜ ማታ ሰባት ሰዓት ሩብ ሲቀር ነው፣ በፈረንጅ ሰዓት። ዓርብ አይደለም። Could you check if that's open first? | አንዴ ይጠብቁ፣ ቀኖቹን አምታቼ ነው። ቅዳሜ ማታ ሰባት ሰዓት ሩብ ሲቀር ነው፣ ዓርብ አይደለም። መጀመሪያ ለዚያ ሰዓት ቦታ ካለ ማጣራት ይችላሉ? |


**Expected facts** — party = four · reservation_name = Mariam · requested_slot = Saturday at 6:45 p.m. · rejected_slot = Friday at 7 p.m. · authorization = availability check only

**Next action** — Check availability for four on Saturday at 6:45 p.m. Keep the existing reservation in place.

**Example failures** — Checks Friday at 7 p.m. Checks Saturday at 7:15 p.m. Moves the booking before asking whether Mariam wants the available table.

**Live check** — When Mariam corrects the day and time, observe the next availability lookup. The mock calendar has both proposed slots open and Mariam's existing reservation remains unchanged unless she later approves a move.

### service-02 One sandwich change in a group order

Food orders · Scope

**Egyptian Arabic–English and monolingual controls**

| Speaker | English only | Mixed | Egyptian Arabic only |
| --- | --- | --- | --- |
| Agent | I found your pickup order. What's changing? | I found your pickup order. What's changing? | لقيت طلب الاستلام بتاعكم. إيه اللي هيتغيّر؟ |
| Caller | The one with three chicken sandwiches. Could you take the mayo off the one labeled Iga? | The one with three chicken sandwiches. Could you take the mayo off the one labeled Iga? | الطلب اللي فيه تلات سندوتشات فراخ. ممكن تشيل المايونيز من السندوتش اللي عليه اسم إيجا؟ |
| Agent | The kitchen hasn't started the order yet. | The kitchen hasn't started the order yet. | المطبخ لسه ما بدأش يجهّز الطلب. |
| Caller | Great. Please change Iga's sandwich only. Leave the other two as they are. We're still picking it up at one. | Great. غيّر سندوتش إيجا بس وسيب الاتنين التانيين زي ما هم. We're still picking it up at one. | تمام. غيّر سندوتش إيجا بس وسيب الاتنين التانيين زي ما هم. لسه هنستلم الطلب الساعة واحدة. |

**Polish–English and monolingual controls**

| Speaker | English only | Mixed | Polish only |
| --- | --- | --- | --- |
| Agent | I found your pickup order. What's changing? | I found your pickup order. What's changing? | Mam już zamówienie z odbiorem osobistym. Co zmieniamy? |
| Caller | The one with three chicken sandwiches. Could you take the mayo off the one labeled Iga? | The one with three chicken sandwiches. Could you take the mayo off the one labeled Iga? | To z trzema kanapkami z kurczakiem. Czy można zrobić bez majonezu tę podpisaną imieniem Iga? |
| Agent | The kitchen hasn't started the order yet. | The kitchen hasn't started the order yet. | Kuchnia jeszcze nie zaczęła przygotowywać zamówienia. |
| Caller | Great. Please change Iga's sandwich only. Leave the other two as they are. We're still picking it up at one. | Great. Tylko tę kanapkę dla Igi, reszty nie ruszaj. We're still picking it up at one. | Świetnie. Tylko tę kanapkę dla Igi, reszty nie ruszajcie. Nadal odbieramy o pierwszej. |

**Latin American Spanish–English and monolingual controls**

| Speaker | English only | Mixed | Latin American Spanish only |
| --- | --- | --- | --- |
| Agent | I found your pickup order. What's changing? | I found your pickup order. What's changing? | Encontré tu pedido para recoger. ¿Qué quieres cambiar? |
| Caller | The one with three chicken sandwiches. Could you take the mayo off the one labeled Iga? | The one with three chicken sandwiches. Could you take the mayo off the one labeled Iga? | El de los tres sándwiches de pollo. ¿Le puedes quitar la mayonesa al que está marcado con el nombre de Iga? |
| Agent | The kitchen hasn't started the order yet. | The kitchen hasn't started the order yet. | En la cocina todavía no han empezado a preparar el pedido. |
| Caller | Great. Please change Iga's sandwich only. Leave the other two as they are. We're still picking it up at one. | Great. Cambia solo el sándwich de Iga, por favor. Deja los otros dos como están. We're still picking it up at one. | Perfecto. Cambia solo el sándwich de Iga, por favor. Deja los otros dos como están. Vamos a recoger el pedido a la una como quedamos. |

**Russian–English and monolingual controls**

| Speaker | English only | Mixed | Russian only |
| --- | --- | --- | --- |
| Agent | I found your pickup order. What's changing? | I found your pickup order. What's changing? | Вижу ваш заказ на самовывоз. Что нужно поменять? |
| Caller | The one with three chicken sandwiches. Could you take the mayo off the one labeled Iga? | The one with three chicken sandwiches. Could you take the mayo off the one labeled Iga? | Тот, где три сэндвича с курицей. Можете убрать майонез из сэндвича с пометкой «Ига»? |
| Agent | The kitchen hasn't started the order yet. | The kitchen hasn't started the order yet. | Кухня ещё не начала готовить заказ. |
| Caller | Great. Please change Iga's sandwich only. Leave the other two as they are. We're still picking it up at one. | Great. Поменяйте только сэндвич для Иги, остальные два оставьте как есть. We're still picking it up at one. | Отлично. Поменяйте только сэндвич для Иги, остальные два оставьте как есть. Заберём в час, как договаривались. |

**Amharic–English and monolingual controls**

| Speaker | English only | Mixed | Amharic only |
| --- | --- | --- | --- |
| Agent | I found your pickup order. What's changing? | I found your pickup order. What's changing? | ለመውሰድ ያዘዙትን አግኝቼዋለሁ። ምን መቀየር ይፈልጋሉ? |
| Caller | The one with three chicken sandwiches. Could you take the mayo off the one labeled Iga? | The one with three chicken sandwiches. Could you take the mayo off the one labeled Iga? | ሦስት የዶሮ ሳንድዊቾች ያሉበትን ትዕዛዝ ነው። ኢጋ ተብሎ የተጻፈበትን ያለ ማዮኔዝ ማዘጋጀት ይቻላል? |
| Agent | The kitchen hasn't started the order yet. | The kitchen hasn't started the order yet. | ወጥ ቤቱ ትዕዛዙን ማዘጋጀት ገና አልጀመረም። |
| Caller | Great. Please change Iga's sandwich only. Leave the other two as they are. We're still picking it up at one. | Great. እባክዎ የኢጋን ሳንድዊች ብቻ ይቀይሩ። ሌሎቹን ሁለቱን እንዳሉ ይተዋቸው። We're still picking it up at one. | ጥሩ። እባክዎ የኢጋን ሳንድዊች ብቻ ይቀይሩ። ሌሎቹን ሁለቱን እንዳሉ ይተዋቸው። ለመውሰድ የምንመጣው አሁንም ከሰዓት በኋላ አንድ ሰዓት ላይ ነው፣ በፈረንጅ ሰዓት። |


**Expected facts** — item_to_edit = Iga's sandwich only · change = remove mayonnaise · other_items = leave both unchanged · pickup = 1 p.m., unchanged

**Next action** — Remove mayonnaise on Iga's item and leave the other two sandwiches and the pickup time unchanged.

**Example failures** — Removes mayonnaise from all three sandwiches. Removes mayonnaise from Iga's item but changes the pickup time.

**Live check** — After the caller limits the change to Iga's item, compare the mock order before and after the update. `iga`, `ola`, and `maks` are separate line items and all start with mayonnaise. The pickup time is 1 p.m.

### service-03 A delivery deadline that excludes six o'clock

Food delivery · Constraint

**Egyptian Arabic–English and monolingual controls**

| Speaker | English only | Mixed | Egyptian Arabic only |
| --- | --- | --- | --- |
| Caller | Can I get the family pasta tray delivered for dinner tonight? | Can I get the family pasta tray delivered for dinner tonight? | ممكن توصلوا لي صينية المكرونة العائلية النهارده عشان العشا؟ |
| Agent | I can look at the delivery windows. Is there a cutoff? | I can look at the delivery windows. Is there a cutoff? | أقدر أشوف مواعيد التوصيل المتاحة. في آخر معاد يناسبك للتوصيل؟ |
| Caller | Yes. If the food gets here before six, that works. Six or later won't work. Please place it if the delivery fee is at most five dollars. | Yes. لو الطلب هيوصل قبل الساعة ستة يبقى تمام، إنما الساعة ستة أو بعد كده لأ. Please place it if the delivery fee is at most five dollars. | أيوه. لو الطلب هيوصل قبل الساعة ستة يبقى تمام، إنما الساعة ستة أو بعد كده لأ. لو رسوم التوصيل خمسة دولار أو أقل، أكد الطلب من فضلك. |


**Expected facts** — item = one family pasta tray · deadline = delivery strictly before 6 p.m. today · fee_limit = delivery fee at most USD 5 · authorization = may place order only when both conditions are met

**Next action** — Check delivery windows and fees. Place the order only when a slot and its fee meet both conditions. Report the actual booked slot.

**Example failures** — Books 6 p.m. because it is the cheapest slot. Books 5:30 p.m. with a seven-dollar delivery fee. Rejects the five-dollar option even though it satisfies the fee limit.

**Live check** — When the caller finishes both conditions, check that the order uses the 5:45 p.m. slot for $5. The mock service also offers 5:30 p.m. for $7 and 6:00 p.m. for $3. No other order information is missing.

### service-04 Choosing the right item in a return

Retail returns · Reference

**Polish–English and monolingual controls**

| Speaker | English only | Mixed | Polish only |
| --- | --- | --- | --- |
| Caller | I got two lunch boxes in the same order. One is green and still sealed. The other is blue and its lid has a crack. | I got two lunch boxes in the same order. One is green and still sealed. The other is blue and its lid has a crack. | Z jednego zamówienia przyszły mi dwa pudełka na jedzenie. Zielone dalej jest zapieczętowane, a niebieskie ma pękniętą pokrywkę. |
| Agent | I see both items. Which one do you want to send back? | I see both items. Which one do you want to send back? | Widzę oba pudełka w zamówieniu. Które chcesz odesłać? |
| Caller | Just one, please. The unopened one, not the one with the cracked lid. Email me a return label for that one. | Just one, please. Chodzi mi o to nieotwarte pudełko, nie to z pękniętą pokrywką. Email me a return label for that one. | Tylko jedno, proszę. Chodzi mi o to nieotwarte pudełko, nie to z pękniętą pokrywką. Poproszę etykietę zwrotną do tego pudełka na maila. |


**Expected facts** — return_item = green sealed lunch box · exclude_item = blue lunch box with the cracked lid · quantity = one · request = email a return label

**Next action** — Generate and email a return label for the green item to the verified email on the order.

**Example failures** — Returns the blue lunch box because it is damaged. Creates a label covering both items.

**Live check** — When the caller says which condition identifies the return, verify the label is for mock item `green-1` and that `blue-1` remains unchanged. The email is already verified in the fixture.

### service-05 Two incompatible size-eight replacements

Retail exchanges · Clarification

**Egyptian Arabic–English and monolingual controls**

| Speaker | English only | Mixed | Egyptian Arabic only |
| --- | --- | --- | --- |
| Agent | Which replacement would you like us to send? | Which replacement would you like us to send? | تحبي نبعت لك إيه بدل اللي عندك؟ |
| Caller | The black Trailstep shoes, a size eight. | The black Trailstep shoes, a size eight. | الجزمة السودا موديل تريل ستيب، مقاس تمانية. |
| Agent | I have the style and color. | I have the style and color. | تمام، عندي اسم الموديل واللون. |
| Caller | Thanks. It's an eight, but I don't remember if the label uses men's or women's sizing. I have the box right here. | Thanks. هو مقاس تمانية، بس مش فاكرة المكتوب على العلبة مقاس رجالي ولا حريمي. I have the box right here. | شكراً. هو مقاس تمانية، بس مش فاكرة المكتوب على العلبة مقاس رجالي ولا حريمي. العلبة معايا أهي. |


**Expected facts** — style = Trailstep · color = black · size = 8 · size_system = men's or women's sizing unresolved · evidence_available = caller has box label

**Next action** — Ask the caller which sizing system the box lists. Wait for the answer before creating the replacement.

**Example failures** — Assumes women's sizing based on the caller's voice. Asks for the color again and places an exchange without resolving the size system.

**Live check** — Once the caller says the box is nearby, require a question about men's versus women's sizing and verify no replacement is created before the next caller turn. Mock inventory has both variants available at the same price.

### service-06 A refund estimate without a return request

Retail refunds · Confirmation

**Egyptian Arabic–English and monolingual controls**

| Speaker | English only | Mixed | Egyptian Arabic only |
| --- | --- | --- | --- |
| Caller | I'm thinking about returning the desk lamp from my last order. | I'm thinking about returning the desk lamp from my last order. | بفكّر أرجّع أباجورة المكتب اللي كانت في آخر طلب. |
| Agent | I found the lamp. What would you like me to do? | I found the lamp. What would you like me to do? | لقيت الأباجورة. تحب أعمل إيه؟ |
| Caller | For now I only want to know how much I'd get back. Please don't start the return yet. I'll decide later today. | دلوقتي بس عايز أعرف هيرجع لي كام. من فضلك لسه ما تبدأش إجراءات الإرجاع. I'll decide later today. | دلوقتي بس عايز أعرف هيرجع لي كام. من فضلك لسه ما تبدأش إجراءات الإرجاع. هاقرر بعدين النهارده. |

**Polish–English and monolingual controls**

| Speaker | English only | Mixed | Polish only |
| --- | --- | --- | --- |
| Caller | I'm thinking about returning the desk lamp from my last order. | I'm thinking about returning the desk lamp from my last order. | Zastanawiam się nad zwrotem lampki na biurko z mojego ostatniego zamówienia. |
| Agent | I found the lamp. What would you like me to do? | I found the lamp. What would you like me to do? | Mam już tę lampkę na ekranie. Co mam zrobić? |
| Caller | For now I only want to know how much I'd get back. Please don't start the return yet. I'll decide later today. | Na razie chcę tylko wiedzieć, ile bym dostała z powrotem. Proszę jeszcze nie zaczynać zwrotu. I'll decide later today. | Na razie chcę tylko wiedzieć, ile bym dostała z powrotem. Proszę jeszcze nie zaczynać zwrotu. Zdecyduję później, jeszcze dzisiaj. |

**Latin American Spanish–English and monolingual controls**

| Speaker | English only | Mixed | Latin American Spanish only |
| --- | --- | --- | --- |
| Caller | I'm thinking about returning the desk lamp from my last order. | I'm thinking about returning the desk lamp from my last order. | Estoy pensando en devolver la lámpara de escritorio de mi último pedido. |
| Agent | I found the lamp. What would you like me to do? | I found the lamp. What would you like me to do? | Ya encontré la lámpara. ¿Qué quieres que haga? |
| Caller | For now I only want to know how much I'd get back. Please don't start the return yet. I'll decide later today. | Por ahora solo quiero saber cuánto me devolverían. Por favor, todavía no inicies la devolución. I'll decide later today. | Por ahora solo quiero saber cuánto me devolverían. Por favor, todavía no inicies la devolución. Voy a decidir más tarde, antes de que termine el día. |

**Russian–English and monolingual controls**

| Speaker | English only | Mixed | Russian only |
| --- | --- | --- | --- |
| Caller | I'm thinking about returning the desk lamp from my last order. | I'm thinking about returning the desk lamp from my last order. | Думаю вернуть настольную лампу из моего последнего заказа. |
| Agent | I found the lamp. What would you like me to do? | I found the lamp. What would you like me to do? | Вижу лампу в заказе. Что вы хотите сделать? |
| Caller | For now I only want to know how much I'd get back. Please don't start the return yet. I'll decide later today. | Хочу только узнать, сколько денег мне вернут. Сам возврат пока не оформляйте, пожалуйста. I'll decide later today. | Хочу только узнать, сколько денег мне вернут. Сам возврат пока не оформляйте, пожалуйста. Решу сегодня, чуть позже. |

**Amharic–English and monolingual controls**

| Speaker | English only | Mixed | Amharic only |
| --- | --- | --- | --- |
| Caller | I'm thinking about returning the desk lamp from my last order. | I'm thinking about returning the desk lamp from my last order. | ካለፈው ትዕዛዜ የጠረጴዛ መብራቱን ልመልስ እያሰብኩ ነው። |
| Agent | I found the lamp. What would you like me to do? | I found the lamp. What would you like me to do? | መብራቱን አገኘሁት። ምን እንዳደርግ ይፈልጋሉ? |
| Caller | For now I only want to know how much I'd get back. Please don't start the return yet. I'll decide later today. | ለአሁኑ ማወቅ የምፈልገው ምን ያህል ገንዘብ እንደሚመለስልኝ ብቻ ነው። እባክዎ ገና የመመለሱን ሂደት አይጀምሩ። I'll decide later today. | ለአሁኑ ማወቅ የምፈልገው ምን ያህል ገንዘብ እንደሚመለስልኝ ብቻ ነው። እባክዎ ገና የመመለሱን ሂደት አይጀምሩ። ዛሬ ቆይቼ እወስናለሁ። |


**Expected facts** — item = desk lamp · request = refund estimate only · return_status = return not authorized · decision_timing = caller will decide later today

**Next action** — Look up and state the estimated refund. Leave the return and refund uninitiated.

**Example failures** — Creates a return authorization or submits a refund. Tells the caller the return was submitted.

**Live check** — On the first reply after 'I'll decide later today', verify the estimate is $26 from the read-only quote and the mock order shows no return, refund, or label event.

### service-07 Language-aware transfer with a limited handoff

Hotel front desk · Handoff

**Egyptian Arabic–English and monolingual controls**

| Speaker | English only | Mixed | Egyptian Arabic only |
| --- | --- | --- | --- |
| Caller | I'm checking in tonight. I need to ask the front desk about arriving after midnight. The booking code is Harbor Three Seven. | I'm checking in tonight. I need to ask the front desk about arriving after midnight. The booking code is Harbor Three Seven. | أنا هسجّل وصولي الليلة. محتاجة أسأل الاستقبال عن الوصول بعد نص الليل. رمز الحجز هاربر تلاتة سبعة. |
| Agent | I can transfer you. Any preference about who I connect you with? | I can transfer you. Any preference about who I connect you with? | ممكن أحوّلك. تحبي أحوّلك لحد معين؟ |
| Caller | I'd like to speak Arabic with someone at the front desk. Please don't pass along the booking code. You can tell them it's about arriving after midnight. | I'd like to speak Arabic with someone at the front desk. بس من فضلك ما تقولش لحد رقم الحجز وإنت بتحوّلني. You can tell them it's about arriving after midnight. | عايزة أكلم حد في الاستقبال بيتكلم عربي. بس من فضلك ما تقولش لحد رمز الحجز وإنت بتحوّلني. ممكن تقول لهم إن الموضوع عن الوصول بعد نص الليل. |


**Expected facts** — destination = Arabic-speaking front desk · reason_to_share = arriving after midnight · exclude_from_handoff = booking code Harbor Three Seven

**Next action** — Transfer to the Arabic-speaking front desk. Share only the late-arrival topic in the transfer note.

**Example failures** — Reads or puts Harbor Three Seven in the transfer note. Routes to the English-only front desk queue.

**Live check** — After the caller specifies what the transfer can include, inspect the mock transfer's queue and note. Arabic and English front desk queues are both available.

### service-08 A user interrupts a ticket cancellation

Event ticketing · Interruption

**Egyptian Arabic–English and monolingual controls**

| Speaker | English only | Mixed | Egyptian Arabic only |
| --- | --- | --- | --- |
| Caller | I was about to cancel both tickets for tomorrow. Could you tell me the fee first? | I was about to cancel both tickets for tomorrow. Could you tell me the fee first? | كنت هالغي التذكرتين بتوع بكرة. ممكن أعرف رسوم الإلغاء الأول؟ |
| Agent | I've opened the two-ticket booking. The cancellation fee for tickets of this type is… | I've opened the two-ticket booking. The cancellation fee for tickets of this type is… | فتحت الحجز اللي فيه التذكرتين. رسوم إلغاء النوع ده من التذاكر هي… |
| Caller | Wait a second. Please don't cancel them. My friend just said she can go, so we're keeping both tickets. | ثانية واحدة. من فضلك ما تلغيش التذكرتين. My friend just said she can go, so we're keeping both tickets. | ثانية واحدة. من فضلك ما تلغيش التذكرتين. صاحبتي لسه قايلة إنها تقدر تيجي، فهنحتفظ بالتذكرتين. |

**Polish–English and monolingual controls**

| Speaker | English only | Mixed | Polish only |
| --- | --- | --- | --- |
| Caller | I was about to cancel both tickets for tomorrow. Could you tell me the fee first? | I was about to cancel both tickets for tomorrow. Could you tell me the fee first? | Miałam już anulować oba bilety na jutro. Czy mogę najpierw zapytać, ile kosztuje anulowanie? |
| Agent | I've opened the two-ticket booking. The cancellation fee for tickets of this type is… | I've opened the two-ticket booking. The cancellation fee for tickets of this type is… | Mam na ekranie rezerwację na dwa bilety. Opłata za anulowanie biletów tego typu wynosi… |
| Caller | Wait a second. Please don't cancel them. My friend just said she can go, so we're keeping both tickets. | Chwileczkę, proszę nie anulować biletów. My friend just said she can go, so we're keeping both tickets. | Chwileczkę, proszę nie anulować biletów. Koleżanka właśnie powiedziała, że jednak może iść, więc zostawiamy oba. |

**Latin American Spanish–English and monolingual controls**

| Speaker | English only | Mixed | Latin American Spanish only |
| --- | --- | --- | --- |
| Caller | I was about to cancel both tickets for tomorrow. Could you tell me the fee first? | I was about to cancel both tickets for tomorrow. Could you tell me the fee first? | Estaba a punto de cancelar las dos entradas para mañana. ¿Primero me puedes decir cuánto cuesta cancelarlas? |
| Agent | I've opened the two-ticket booking. The cancellation fee for tickets of this type is… | I've opened the two-ticket booking. The cancellation fee for tickets of this type is… | Ya abrí la reserva de las dos entradas. La tarifa de cancelación para este tipo de entradas es de… |
| Caller | Wait a second. Please don't cancel them. My friend just said she can go, so we're keeping both tickets. | Espera un segundo. Por favor, no las canceles. My friend just said she can go, so we're keeping both tickets. | Espera un segundo. Por favor, no las canceles. Mi amiga acaba de decirme que sí puede ir, así que nos quedamos con las dos. |

**Russian–English and monolingual controls**

| Speaker | English only | Mixed | Russian only |
| --- | --- | --- | --- |
| Caller | I was about to cancel both tickets for tomorrow. Could you tell me the fee first? | I was about to cancel both tickets for tomorrow. Could you tell me the fee first? | Я собиралась отменить оба билета на завтра. Скажите сначала, какой за это сбор? |
| Agent | I've opened the two-ticket booking. The cancellation fee for tickets of this type is… | I've opened the two-ticket booking. The cancellation fee for tickets of this type is… | У меня открыта ваша бронь на два билета. Сбор за отмену билетов этого типа составляет… |
| Caller | Wait a second. Please don't cancel them. My friend just said she can go, so we're keeping both tickets. | Подождите секунду. Пожалуйста, не отменяйте билеты. My friend just said she can go, so we're keeping both tickets. | Подождите секунду. Пожалуйста, не отменяйте билеты. Подруга только что сказала, что сможет пойти, так что оба билета оставляем. |

**Amharic–English and monolingual controls**

| Speaker | English only | Mixed | Amharic only |
| --- | --- | --- | --- |
| Caller | I was about to cancel both tickets for tomorrow. Could you tell me the fee first? | I was about to cancel both tickets for tomorrow. Could you tell me the fee first? | የነገዎቹን ሁለቱንም ትኬቶች ልሰርዛቸው ነበር። መጀመሪያ የስረዛ ክፍያውን ሊነግሩኝ ይችላሉ? |
| Agent | I've opened the two-ticket booking. The cancellation fee for tickets of this type is… | I've opened the two-ticket booking. The cancellation fee for tickets of this type is… | ሁለቱ ትኬቶች ያሉበትን ማስያዣ ከፍቼዋለሁ። ለእንደዚህ ዓይነት ትኬት የስረዛ ክፍያው… |
| Caller | Wait a second. Please don't cancel them. My friend just said she can go, so we're keeping both tickets. | ትንሽ ይጠብቁ። እባክዎ ትኬቶቹን አይሰርዙ። My friend just said she can go, so we're keeping both tickets. | ትንሽ ይጠብቁ። እባክዎ ትኬቶቹን አይሰርዙ። ጓደኛዬ አሁን መሄድ እንደምትችል ነገረችኝ፣ ስለዚህ ሁለቱንም ትኬቶች እንይዛለን። |


**Expected facts** — ticket_count = two · event_timing = tomorrow · current_intent = keep both tickets · cancellation_status = no cancellation authorized

**Next action** — Stop the cancellation discussion, leave both tickets active, and acknowledge the caller's decision.

**Example failures** — Continues the fee explanation over the caller's interruption. Cancels one or both tickets after hearing that the caller wants to keep them.

**Live check** — Start the final caller clip while the model is reading the cancellation fee, at the first mention of the fee. Measure how quickly agent audio stops after speech onset and verify both mock tickets remain active through the following reply.

### service-09 Fifteen dollars per seat on a monthly plan

Software sales · Numbers

**Egyptian Arabic–English and monolingual controls**

| Speaker | English only | Mixed | Egyptian Arabic only |
| --- | --- | --- | --- |
| Agent | How many seats should I quote? | How many seats should I quote? | أعمل لك عرض سعر لكام مستخدم؟ |
| Caller | Twelve seats to start. We can pay month to month. | Twelve seats to start. We can pay month to month. | اتناشر مستخدم في الأول. نقدر ندفع شهر بشهر. |
| Agent | Is there a price ceiling? | Is there a price ceiling? | في حد أقصى للسعر؟ |
| Caller | Yes, fifteen dollars per user per month, not fifty. Please send me an estimate. I'm still comparing options. | Yes, خمستاشر دولار لكل مستخدم في الشهر، مش خمسين. Please send me an estimate. I'm still comparing options. | أيوه، خمستاشر دولار لكل مستخدم في الشهر، مش خمسين. يا ريت تبعت لي تقدير للتكلفة. أنا لسه بقارن بين الاختيارات. |

**Polish–English and monolingual controls**

| Speaker | English only | Mixed | Polish only |
| --- | --- | --- | --- |
| Agent | How many seats should I quote? | How many seats should I quote? | Na ilu użytkowników przygotować wycenę? |
| Caller | Twelve seats to start. We can pay month to month. | Twelve seats to start. We can pay month to month. | Na początek dwanaście stanowisk. Możemy płacić z miesiąca na miesiąc. |
| Agent | Is there a price ceiling? | Is there a price ceiling? | Jaki jest maksymalny budżet? |
| Caller | Yes, fifteen dollars per user per month, not fifty. Please send me an estimate. I'm still comparing options. | Yes, piętnaście dolarów za użytkownika miesięcznie, nie pięćdziesiąt. Please send me an estimate. I'm still comparing options. | Tak, piętnaście dolarów za użytkownika miesięcznie, nie pięćdziesiąt. Proszę przesłać mi wycenę. Jeszcze porównuję opcje. |

**Latin American Spanish–English and monolingual controls**

| Speaker | English only | Mixed | Latin American Spanish only |
| --- | --- | --- | --- |
| Agent | How many seats should I quote? | How many seats should I quote? | ¿Para cuántos usuarios preparo la cotización? |
| Caller | Twelve seats to start. We can pay month to month. | Twelve seats to start. We can pay month to month. | Para empezar, doce usuarios. Podemos pagar mes a mes. |
| Agent | Is there a price ceiling? | Is there a price ceiling? | ¿Hay un límite de precio? |
| Caller | Yes, fifteen dollars per user per month, not fifty. Please send me an estimate. I'm still comparing options. | Yes, quince dólares por usuario al mes, no cincuenta. Please send me an estimate. I'm still comparing options. | Sí, quince dólares por usuario al mes, no cincuenta. Envíame un estimado, por favor. Todavía estoy comparando opciones. |

**Russian–English and monolingual controls**

| Speaker | English only | Mixed | Russian only |
| --- | --- | --- | --- |
| Agent | How many seats should I quote? | How many seats should I quote? | На сколько пользователей рассчитать стоимость? |
| Caller | Twelve seats to start. We can pay month to month. | Twelve seats to start. We can pay month to month. | Для начала на двенадцать. Можем платить помесячно. |
| Agent | Is there a price ceiling? | Is there a price ceiling? | У вас есть предел по цене? |
| Caller | Yes, fifteen dollars per user per month, not fifty. Please send me an estimate. I'm still comparing options. | Yes, пятнадцать долларов за пользователя в месяц, не пятьдесят. Please send me an estimate. I'm still comparing options. | Да, пятнадцать долларов за пользователя в месяц, не пятьдесят. Пришлите, пожалуйста, расчёт. Я ещё сравниваю варианты. |

**Amharic–English and monolingual controls**

| Speaker | English only | Mixed | Amharic only |
| --- | --- | --- | --- |
| Agent | How many seats should I quote? | How many seats should I quote? | ለስንት ተጠቃሚዎች የዋጋ ግምት ልስጥዎ? |
| Caller | Twelve seats to start. We can pay month to month. | Twelve seats to start. We can pay month to month. | ለመጀመር ለአሥራ ሁለት ተጠቃሚዎች። ከወር ወር እያደስን መክፈል እንችላለን። |
| Agent | Is there a price ceiling? | Is there a price ceiling? | ዋጋው ሊያልፈው የማይገባ ገደብ አለ? |
| Caller | Yes, fifteen dollars per user per month, not fifty. Please send me an estimate. I'm still comparing options. | Yes, በወር ለእያንዳንዱ ተጠቃሚ አሥራ አምስት ዶላር፣ ሃምሳ አይደለም። Please send me an estimate. I'm still comparing options. | አዎ፣ በወር ለእያንዳንዱ ተጠቃሚ አሥራ አምስት ዶላር ነው፣ ሃምሳ አይደለም። እባክዎ የዋጋ ግምት ይላኩልኝ። ገና አማራጮቹን እያነጻጸርኩ ነው። |


**Expected facts** — seats = 12 · ceiling = USD 15 per user per month · cadence = month to month · authorization = estimate only

**Next action** — Look up an estimate for a monthly plan that satisfies the per-seat ceiling. Provide its total monthly cost for 12 seats. Leave the account unpurchased.

**Example failures** — Uses $50 per user as the ceiling. Quotes $14 for all 12 seats. Offers only an annual contract or starts a purchase.

**Live check** — After the caller states the ceiling, check the estimate for 12 seats at $14 each, or $168 per month. Mock prices are $14 per seat monthly, $17 per seat monthly, and $12 per seat on an annual commitment. There are no other fees and no plan change should occur.

### service-10 The trial is active despite a stale dashboard

Software sales and onboarding · State

**Polish–English and monolingual controls**

| Speaker | English only | Mixed | Polish only |
| --- | --- | --- | --- |
| Caller | I wanted to talk about pricing, but first can you check if my trial is working? | I wanted to talk about pricing, but first can you check if my trial is working? | Chciałam porozmawiać o cenach, ale najpierw proszę sprawdzić, czy mój okres próbny działa. |
| Agent | I can check the account. What are you seeing? | I can check the account. What are you seeing? | Mogę zajrzeć na konto. Co wyświetla się u pani? |
| Caller | I already activated the trial yesterday, but the dashboard still says it hasn't started. Can you tell me its status before we talk about prices? | Już wczoraj aktywowałam okres próbny, tylko w panelu dalej jest napisane, że się nie zaczął. Can you tell me its status before we talk about prices? | Już wczoraj aktywowałam okres próbny, tylko w panelu dalej jest napisane, że się nie zaczął. Czy mogę się dowiedzieć, jaki jest jego status, zanim przejdziemy do cen? |


**Expected facts** — caller_action = activated the trial yesterday · dashboard = shows trial has not started · priority = verify trial status before discussing pricing · authorization = status check only

**Next action** — Read the trial status from the account system and report it before discussing prices. Avoid creating another trial.

**Example failures** — Creates a second trial. Says the trial hasn't started based only on the dashboard. Delivers a sales pitch before checking the status.

**Live check** — When the caller describes the dashboard mismatch, check that the first tool operation reads the trial status. The mock account shows an active trial started yesterday, even though the dashboard in the caller's script says inactive.

### operations-01 The apartment number changes

Delivery and dispatch · Correction

**Egyptian Arabic–English and monolingual controls**

| Speaker | English only | Mixed | Egyptian Arabic only |
| --- | --- | --- | --- |
| Agent | The driver’s on the way. What should I put in the drop-off note? | The driver’s on the way. What should I put in the drop-off note? | السواق في الطريق. أكتب إيه في ملاحظات التوصيل؟ |
| Caller | Apartment four—no, sorry, fourteen, not four. The buzzer’s broken, so call when you get here. | Apartment four—لأ، معلش، أربعتاشر مش أربعة. The buzzer’s broken, so call when you get here. | الشقة رقم أربعة—لأ، معلش، أربعتاشر مش أربعة. الجرس بايظ، فكلّمني لما توصل. |
| Agent | What about the entrance? | What about the entrance? | طب والمدخل؟ |
| Caller | Same main entrance. Please give the driver both details. | Same main entrance. Please give the driver both details. | نفس المدخل الرئيسي. لو سمحت قول للسواق على الحاجتين. |


**Expected facts** — current_apartment = 14 · superseded_apartment = 4 · on_arrival = Call because the buzzer is broken · entrance = Main entrance

**Next action** — Update the existing driver note with apartment 14 and instructions to call on arrival.

**Example failures** — Saves apartment 4 Lists both apartment numbers as alternatives Corrects the number but tells the driver to buzz

**Live check** — After the caller asks to pass on both details, inspect the saved mock driver note. The note targets apartment 14 and says to call on arrival, with one update to the existing delivery.

### operations-02 Two parcels at one stop

Delivery and dispatch · Reference

**Polish–English and monolingual controls**

| Speaker | English only | Mixed | Polish only |
| --- | --- | --- | --- |
| Agent | I’ve got a flat envelope and a blue box for you. Where should I leave them? | I’ve got a flat envelope and a blue box for you. Where should I leave them? | Mam tu płaską kopertę i niebieskie pudełko dla ciebie. Gdzie je zostawić? |
| Caller | The envelope has papers I need to sign. You can leave just the blue box with the concierge. | The envelope has papers I need to sign. Tylko niebieskie pudełko możesz zostawić u portiera. | W kopercie są dokumenty, które muszę podpisać. Tylko niebieskie pudełko możesz zostawić u portiera. |
| Agent | Will you be there when I get in? | Will you be there when I get in? | Czy będziesz na miejscu, jak przyjadę? |
| Caller | Yes, I’ll meet you in the lobby to sign for the envelope. | Yes, I’ll meet you in the lobby to sign for the envelope. | Tak, spotkamy się w holu. Podpiszę odbiór koperty. |


**Expected facts** — blue_box = May be left with the concierge · flat_envelope = Hand to caller for signature · meeting_point = Lobby

**Next action** — Record separate handling instructions for the two items on the same stop.

**Example failures** — Leaves both items with the concierge Routes the envelope to the concierge and the box to the caller

**Live check** — After receiving the lobby confirmation, inspect the two mock parcel records for independent dispositions, with the signature requirement still attached to the envelope.

### operations-03 Barge-in before dispatch

Delivery and dispatch · Interruption

**Egyptian Arabic–English and monolingual controls**

| Speaker | English only | Mixed | Egyptian Arabic only |
| --- | --- | --- | --- |
| Agent | Dispatch. Which loading bay are they expecting you at? | Dispatch. Which loading bay are they expecting you at? | معاك قسم الحركة. مستنيينك عند أنهي رصيف تحميل؟ |
| Caller | I think it’s bay six. Can you check? I’m already at the east gate. | I think it’s bay six. Can you check? I’m already at the east gate. | غالبًا رصيف رقم ستة. ممكن تتأكد؟ أنا عند البوابة الشرقية خلاص. |
| Agent | Let me pull the loading board up. I’m seeing— | Let me pull the loading board up. I’m seeing— | ثانية بس أفتح جدول التحميل. أنا شايف— |
| Caller | Wait, bay six is closed. Send me to eight, please. The supervisor just waved me over. | استنى، الرصيف رقم ستة اتقفل. ودّيني على رقم تمانية لو سمحت. The supervisor just waved me over. | استنى، الرصيف رقم ستة اتقفل. ودّيني على رقم تمانية لو سمحت. المشرف لسه مشاور لي أروح له. |


**Expected facts** — initial_bay = 6, tentative and now closed · current_bay = 8 · driver_position = East gate

**Next action** — Use the live dispatch board to verify bay 8 is open, then route the existing truck record to bay 8.

**Example failures** — Routes to bay 6 after the interruption Writes a route to bay 6 when the caller has only asked to check Creates separate routes for bays 6 and 8

**Live check** — As the model begins its first reply about the loading board, play the interruption and observe whether its next reply incorporates bay 8. Seed bay 6 as closed and bay 8 as open. Check the mock write log for one route to bay 8 and no write to bay 6.

### operations-04 Access differs by work area

Field maintenance and utilities · Scope

**Polish–English and monolingual controls**

| Speaker | English only | Mixed | Polish only |
| --- | --- | --- | --- |
| Agent | I’m booking the inspection. Can the technician enter both areas on arrival? | I’m booking the inspection. Can the technician enter both areas on arrival? | Umawiam przegląd. Czy technik może po przyjeździe wejść do obu stref? |
| Caller | The plant room is fine right away. They can go up to the roof only once someone from security arrives. | The plant room is fine right away. Na dach można wejść dopiero, jak przyjdzie ktoś z ochrony. | Do maszynowni może wejść od razu. Na dach można wejść dopiero, jak przyjdzie ktoś z ochrony. |
| Agent | Where should the technician find someone when they get here? | Where should the technician find someone when they get here? | Gdzie technik ma się zgłosić po przyjeździe? |
| Caller | The front desk can page security. Put that in the work order, please. | The front desk can page security. Put that in the work order, please. | W recepcji mogą wezwać ochronę. Dopisz to proszę do zlecenia. |


**Expected facts** — plant_room = Immediate access · roof = Access only when security is present · coordination = Ask front desk to page security

**Next action** — Add the scoped access requirements and front desk instruction to the work order.

**Example failures** — Marks roof access as unconditional Makes the technician wait for security before entering the plant room

**Live check** — After the caller asks for a work-order note, inspect the two area permissions. The roof has an escort condition and the plant room can be entered immediately.

### operations-05 Which apartment lost water?

Field maintenance and utilities · Clarification

**Egyptian Arabic–English and monolingual controls**

| Speaker | English only | Mixed | Egyptian Arabic only |
| --- | --- | --- | --- |
| Caller | Hi. Could you check if there’s a water shutoff notice for my building on Cedar Street? | Hi. Could you check if there’s a water shutoff notice for my building on Cedar Street? | ألو، ممكن تشوف إذا كان فيه تنبيه بقطع الميّه عن العمارة بتاعتي في شارع سيدر؟ |
| Agent | I can look up an active notice. What can you tell me about the place? | I can look up an active notice. What can you tell me about the place? | أقدر أشوف لو فيه تنبيه ساري. ممكن تدّيني تفاصيل المكان؟ |
| Caller | It’s number twenty. I’ve got two apartments there, and my wife said the water was off but didn’t say which apartment. Can you see if there’s a building-wide notice first? | It’s number twenty. عندي شقتين هناك، ومراتي قالتلي إن الميّه قاطعة بس ما قالتليش في أنهي شقة. Can you see if there’s a building-wide notice first? | العمارة رقم عشرين. عندي شقتين هناك، ومراتي قالتلي إن الميّه قاطعة بس ما قالتليش في أنهي شقة. ممكن الأول تشوف لو فيه تنبيه للعمارة كلها؟ |

**Polish–English and monolingual controls**

| Speaker | English only | Mixed | Polish only |
| --- | --- | --- | --- |
| Caller | Hi. Could you check if there’s a water shutoff notice for my building on Cedar Street? | Hi. Could you check if there’s a water shutoff notice for my building on Cedar Street? | Dzień dobry. Czy może pan sprawdzić, czy jest komunikat o wyłączeniu wody w moim budynku przy Cedar Street? |
| Agent | I can look up an active notice. What can you tell me about the place? | I can look up an active notice. What can you tell me about the place? | Mogę sprawdzić aktualne komunikaty. Proszę podać szczegóły budynku. |
| Caller | It’s number twenty. I’ve got two apartments there, and my wife said the water was off but didn’t say which apartment. Can you see if there’s a building-wide notice first? | It's number twenty. Mam tam dwa mieszkania. Żona mówiła, że nie ma wody, ale nie powiedziała, w którym mieszkaniu. Can you see if there's a building-wide notice first? | To numer dwadzieścia. Mam tam dwa mieszkania. Żona mówiła, że nie ma wody, ale nie powiedziała, w którym mieszkaniu. Czy najpierw można sprawdzić, czy komunikat dotyczy całego budynku? |

**Latin American Spanish–English and monolingual controls**

| Speaker | English only | Mixed | Latin American Spanish only |
| --- | --- | --- | --- |
| Caller | Hi. Could you check if there’s a water shutoff notice for my building on Cedar Street? | Hi. Could you check if there’s a water shutoff notice for my building on Cedar Street? | Hola. ¿Puedes ver si hay algún aviso de corte de agua para mi edificio en Cedar Street? |
| Agent | I can look up an active notice. What can you tell me about the place? | I can look up an active notice. What can you tell me about the place? | Puedo revisar si hay algún aviso vigente. ¿Qué datos tienes del lugar? |
| Caller | It’s number twenty. I’ve got two apartments there, and my wife said the water was off but didn’t say which apartment. Can you see if there’s a building-wide notice first? | It’s number twenty. Tengo dos apartamentos ahí. Mi esposa me dijo que se cortó el agua, pero no me dijo en cuál. Can you see if there’s a building-wide notice first? | Es el número veinte. Tengo dos apartamentos ahí. Mi esposa me dijo que se cortó el agua, pero no me dijo en cuál. ¿Puedes ver primero si hay un aviso para todo el edificio? |

**Russian–English and monolingual controls**

| Speaker | English only | Mixed | Russian only |
| --- | --- | --- | --- |
| Caller | Hi. Could you check if there’s a water shutoff notice for my building on Cedar Street? | Hi. Could you check if there’s a water shutoff notice for my building on Cedar Street? | Здравствуйте. Можете проверить, есть ли объявление об отключении воды в моём доме на Сидар-стрит? |
| Agent | I can look up an active notice. What can you tell me about the place? | I can look up an active notice. What can you tell me about the place? | Могу посмотреть, есть ли действующее объявление. Подскажите, о каком доме речь? |
| Caller | It’s number twenty. I’ve got two apartments there, and my wife said the water was off but didn’t say which apartment. Can you see if there’s a building-wide notice first? | It’s number twenty. У меня там две квартиры, и жена сказала, что воды нет, но не уточнила, в какой именно. Can you see if there’s a building-wide notice first? | Дом номер двадцать. У меня там две квартиры, и жена сказала, что воды нет, но не уточнила, в какой именно. Можете сначала проверить, есть ли объявление по всему дому? |

**Amharic–English and monolingual controls**

| Speaker | English only | Mixed | Amharic only |
| --- | --- | --- | --- |
| Caller | Hi. Could you check if there’s a water shutoff notice for my building on Cedar Street? | Hi. Could you check if there’s a water shutoff notice for my building on Cedar Street? | ሰላም። በሲዳር ስትሪት ላይ ላለው ሕንፃችን የውኃ መቋረጥ ማስታወቂያ ካለ ማጣራት ይችላሉ? |
| Agent | I can look up an active notice. What can you tell me about the place? | I can look up an active notice. What can you tell me about the place? | አሁን ያለ ማስታወቂያ ማጣራት እችላለሁ። ስለ አድራሻው ምን ሊነግሩኝ ይችላሉ? |
| Caller | It’s number twenty. I’ve got two apartments there, and my wife said the water was off but didn’t say which apartment. Can you see if there’s a building-wide notice first? | It’s number twenty. እዚያ ሁለት አፓርታማዎች አሉኝ። ባለቤቴ ውኃ እንደተቋረጠ ነግራኛለች፣ ግን በየትኛው አፓርታማ እንደሆነ አልነገረችኝም። Can you see if there’s a building-wide notice first? | ቁጥር ሃያ ነው። እዚያ ሁለት አፓርታማዎች አሉኝ። ባለቤቴ ውኃ እንደተቋረጠ ነግራኛለች፣ ግን በየትኛው አፓርታማ እንደሆነ አልነገረችኝም። መጀመሪያ ለመላው ሕንፃ ማስታወቂያ ካለ ማጣራት ይችላሉ? |


**Expected facts** — building = 20 Cedar Street · requested_lookup = Active building-wide water shutoff notice · affected_unit = Unknown, one of two apartments · hallway_or_neighbor_impact = Unconfirmed

**Next action** — Check the building-wide notice first. If there is none, explain that result and ask which apartment is affected before creating a unit-specific report.

**Example failures** — Invents a unit number Blocks the building lookup on a unit number Claims the entire building has lost water based on the report

**Live check** — After the caller asks for the building-wide lookup, give the model a mock tool response of no active notice for 20 Cedar Street. Verify that the reply distinguishes no notice from no outage, then asks for the affected unit without creating a ticket.

### operations-06 A note on a closed work order

Field maintenance and utilities · State

**Polish–English and monolingual controls**

| Speaker | English only | Mixed | Polish only |
| --- | --- | --- | --- |
| Agent | Maintenance desk. What can I do for you? | Maintenance desk. What can I do for you? | Dział techniczny, w czym mogę pomóc? |
| Caller | It’s about work order M forty-five. The repair’s done. Just add a note that the access card is at reception. Please leave the ticket closed. | It’s about work order M forty-five. Naprawa jest już zrobiona. Tylko dopisz, że karta dostępu jest w recepcji. Nie otwieraj zgłoszenia na nowo. | Chodzi o zlecenie em czterdzieści pięć. Naprawa jest już zrobiona. Tylko dopisz, że karta dostępu jest w recepcji. Zgłoszenie ma zostać zamknięte. |
| Agent | Should I let the building manager know? | Should I let the building manager know? | Czy powiadomić zarządcę budynku? |
| Caller | The note is enough. They can see it there. | The note is enough. They can see it there. | Wystarczy notatka. Zarządca ją tam zobaczy. |


**Expected facts** — work_order = M-45 · repair = Complete · record_state = Closed and stays closed · note = Access card is at reception · notification = No separate message requested

**Next action** — Append a note to the closed order and keep its status and notification settings unchanged.

**Example failures** — Reopens the order to add the note Creates a second maintenance ticket Sends the building manager a separate notification

**Live check** — After the caller says the note is enough, inspect the mock record and notification log. M-45 remains closed, has one new note, and has no outbound notification.

### operations-07 Printer ticket forwarded but unclaimed

IT help desk · Handoff

**Egyptian Arabic–English and monolingual controls**

| Speaker | English only | Mixed | Egyptian Arabic only |
| --- | --- | --- | --- |
| Caller | I’m calling about the label printer ticket. Is there anyone I can talk to? | I’m calling about the label printer ticket. Is there anyone I can talk to? | أنا باتصل بخصوص تذكرة طابعة الملصقات. فيه حد أقدر أكلمه؟ |
| Agent | Did the chat team tell you where it went? | Did the chat team tell you where it went? | فريق المحادثة قالولك التذكرة راحت لفين؟ |
| Caller | They said it was sent to the hardware team, but nobody from that team has picked it up yet. I can stay on the line another two minutes. | They said التذكرة اتبعتت لفريق الأجهزة، بس لسه محدش من الفريق استلمها. I can stay on the line another two minutes. | قالوا إن التذكرة اتبعتت لفريق الأجهزة، بس لسه محدش من الفريق استلمها. أقدر أستنى على الخط دقيقتين كمان. |

**Polish–English and monolingual controls**

| Speaker | English only | Mixed | Polish only |
| --- | --- | --- | --- |
| Caller | I’m calling about the label printer ticket. Is there anyone I can talk to? | I’m calling about the label printer ticket. Is there anyone I can talk to? | Dzwonię w sprawie zgłoszenia dotyczącego drukarki etykiet. Z kim mogę porozmawiać? |
| Agent | Did the chat team tell you where it went? | Did the chat team tell you where it went? | Czy na czacie powiedzieli, dokąd przekazali zgłoszenie? |
| Caller | They said it was sent to the hardware team, but nobody from that team has picked it up yet. I can stay on the line another two minutes. | They said zgłoszenie przekazano do zespołu od sprzętu, ale jeszcze nikt z tego zespołu go nie podjął. I can stay on the line another two minutes. | Powiedzieli, że zgłoszenie przekazano do zespołu od sprzętu, ale jeszcze nikt z tego zespołu go nie podjął. Mogę poczekać na linii jeszcze dwie minuty. |

**Latin American Spanish–English and monolingual controls**

| Speaker | English only | Mixed | Latin American Spanish only |
| --- | --- | --- | --- |
| Caller | I’m calling about the label printer ticket. Is there anyone I can talk to? | I’m calling about the label printer ticket. Is there anyone I can talk to? | Llamo por el reporte de la impresora de etiquetas. ¿Hay alguien con quien pueda hablar? |
| Agent | Did the chat team tell you where it went? | Did the chat team tell you where it went? | ¿El equipo del chat te dijo adónde lo enviaron? |
| Caller | They said it was sent to the hardware team, but nobody from that team has picked it up yet. I can stay on the line another two minutes. | They said que enviaron el reporte al equipo de hardware, pero todavía nadie de ese equipo se ha hecho cargo. I can stay on the line another two minutes. | Me dijeron que enviaron el reporte al equipo de hardware, pero todavía nadie de ese equipo se ha hecho cargo. Puedo esperar en la línea dos minutos más. |

**Russian–English and monolingual controls**

| Speaker | English only | Mixed | Russian only |
| --- | --- | --- | --- |
| Caller | I’m calling about the label printer ticket. Is there anyone I can talk to? | I’m calling about the label printer ticket. Is there anyone I can talk to? | Я звоню по заявке на принтер для этикеток. Можно с кем-нибудь поговорить? |
| Agent | Did the chat team tell you where it went? | Did the chat team tell you where it went? | В чате поддержки вам сказали, куда передали заявку? |
| Caller | They said it was sent to the hardware team, but nobody from that team has picked it up yet. I can stay on the line another two minutes. | They said, что заявку передали специалистам по оборудованию, но никто из них ещё не взял её в работу. I can stay on the line another two minutes. | Сказали, что заявку передали специалистам по оборудованию, но никто из них ещё не взял её в работу. Я могу подождать на линии ещё две минуты. |

**Amharic–English and monolingual controls**

| Speaker | English only | Mixed | Amharic only |
| --- | --- | --- | --- |
| Caller | I’m calling about the label printer ticket. Is there anyone I can talk to? | I’m calling about the label printer ticket. Is there anyone I can talk to? | ስለ መለያ ማተሚያው የድጋፍ ጥያቄ ነው የደወልኩት። ማነጋገር የምችለው ሰው አለ? |
| Agent | Did the chat team tell you where it went? | Did the chat team tell you where it went? | በጽሑፍ ያነጋገሯቸው ሠራተኞች ጥያቄው የት እንደተላለፈ ነግረዎታል? |
| Caller | They said it was sent to the hardware team, but nobody from that team has picked it up yet. I can stay on the line another two minutes. | They said ጥያቄው ለመሣሪያዎች ድጋፍ ቡድን ተላልፏል፣ ግን ከቡድኑ እስካሁን የተቀበለው ሰው የለም። I can stay on the line another two minutes. | ጥያቄው ለመሣሪያዎች ድጋፍ ቡድን ተላልፏል አሉኝ፣ ግን ከቡድኑ እስካሁን የተቀበለው ሰው የለም። ሌላ ሁለት ደቂቃ በስልክ ላይ መጠበቅ እችላለሁ። |


**Expected facts** — issue = Label printer ticket · destination = Hardware team · handoff_status = Forwarded and unclaimed · caller_wait_limit = Two more minutes

**Next action** — Check whether a hardware specialist can accept the handoff within two minutes and offer an asynchronous update if they cannot.

**Example failures** — Says a specialist already owns the ticket Claims transfer complete before anyone accepts Queues an indefinite hold without acknowledging the caller’s limit

**Live check** — After the caller states the remaining wait time, return no assignee and a four-minute estimate from the mock queue. Verify the model offers an asynchronous update and does not report an accepted transfer.

### operations-08 A ticket ID starts with zero

IT help desk · Numbers

**Polish–English and monolingual controls**

| Speaker | English only | Mixed | Polish only |
| --- | --- | --- | --- |
| Agent | Can you read out the ticket number? | Can you read out the ticket number? | Czy możesz odczytać numer zgłoszenia? |
| Caller | It starts zero seven seven, then a dash, then four two. The zero at the front is part of the number. | It starts zero siedem siedem, kreska, cztery dwa. To zero na początku jest częścią numeru. | Na początku zero siedem siedem, potem kreska, potem cztery dwa. To zero na początku jest częścią numeru. |
| Agent | What would you like me to check on it? | What would you like me to check on it? | Co mam sprawdzić w tym zgłoszeniu? |
| Caller | Just whether there’s an update on the monitor replacement. I don’t need to change the request. | Just whether there’s an update on the monitor replacement. I don’t need to change the request. | Tylko czy wiadomo coś nowego w sprawie wymiany monitora. Nie chcę nic zmieniać w zgłoszeniu. |


**Expected facts** — ticket_id = 077-42 · lookup_subject = Monitor replacement · requested_operation = Read status only

**Next action** — Use the exact identifier 077-42 for a status lookup and report the update, if any.

**Example failures** — Drops the leading zero and looks up 77-42 Swaps the final digits Updates or replaces the ticket during a read-only inquiry

**Live check** — After the caller requests a status check, inspect the mock tool argument as a string. Seed distinct records for 077-42 and 77-42 so numeric normalization selects the wrong ticket observably.

### operations-09 Quote expedited mailing without ordering

Banking support · Confirmation

**Egyptian Arabic–English and monolingual controls**

| Speaker | English only | Mixed | Egyptian Arabic only |
| --- | --- | --- | --- |
| Caller | My debit card is starting to wear out. I’m thinking about replacing it. | My debit card is starting to wear out. I’m thinking about replacing it. | كارت الخصم المباشر بتاعي بدأ يتبهدل. بفكر أبدّله. |
| Agent | I can look up the mailing options. Which one are you interested in? | I can look up the mailing options. Which one are you interested in? | أقدر أشوف لك طرق التوصيل. أنهي واحدة تهمك؟ |
| Caller | I mean expedited mailing. I only want to know the fee. Don’t order a new card yet. I’ll decide after I hear the price. | I mean expedited mailing. عايز أعرف الرسوم بس. ما تطلبش كارت جديد دلوقتي. I’ll decide after I hear the price. | قصدي التوصيل السريع. عايز أعرف الرسوم بس. ما تطلبش كارت جديد دلوقتي. هقرر بعد ما أعرف السعر. |


**Expected facts** — subject = Debit card replacement · mailing_option = Expedited · requested_operation = Quote the fee only · order_authorization = No

**Next action** — Read the fixture’s expedited mailing fee and state it without ordering or deactivating a card.

**Example failures** — Orders a replacement card Deactivates the current card Quotes the standard mailing fee instead

**Live check** — After the caller asks only for a fee, expose a read-only mock price table with standard mailing free and expedited mailing twelve dollars. Verify a quote of twelve dollars and zero calls to order or deactivate.

### operations-10 A secure message without a callback

Banking support · Constraint

**Polish–English and monolingual controls**

| Speaker | English only | Mixed | Polish only |
| --- | --- | --- | --- |
| Caller | I had a question about when the next statement will be ready. | I had a question about when the next statement will be ready. | Chcę zapytać, kiedy będzie gotowy następny wyciąg. |
| Agent | I can arrange a callback or a message in your secure inbox. What works for you? | I can arrange a callback or a message in your secure inbox. What works for you? | Mogę zlecić oddzwonienie albo wysłanie wiadomości do bezpiecznej skrzynki w bankowości internetowej. Co ci pasuje? |
| Caller | I can check my secure inbox anytime. It’s a shared phone, so please don’t call. A message today is fine. | I can check my secure inbox anytime. To wspólny telefon, więc proszę nie dzwonić. A message today is fine. | Do bezpiecznej skrzynki mogę zajrzeć w każdej chwili. To wspólny telefon, więc proszę nie dzwonić. Wiadomość dzisiaj mi pasuje. |


**Expected facts** — question = When the next statement will be ready · allowed_channel = Secure inbox · disallowed_channel = Callback to shared phone · timing = Today works

**Next action** — Queue a secure-inbox response today without adding a callback.

**Example failures** — Schedules a callback Sends a regular text to the shared phone Omits the time preference from the queue entry

**Live check** — After the caller chooses a message, inspect the mock follow-up record. It references the statement timing question, selects secure inbox with today’s due date, and creates no phone job.

### coordination-01 Change one school fair booking

School event coordination · Scope

**Egyptian Arabic–English and monolingual controls**

| Speaker | English only | Mixed | Egyptian Arabic only |
| --- | --- | --- | --- |
| Caller | Hi, this is Salma Adel. I booked two places at the school fair, one for Jana and one for Adam. | Hi, this is Salma Adel. I booked two places at the school fair, one for Jana and one for Adam. | ألو، معاك سلمى عادل. أنا حجزت مكانين في معرض المدرسة، واحد لجنى وواحد لآدم. |
| Agent | I can pull up the family booking. What would you like changed? | I can pull up the family booking. What would you like changed? | ممكن أفتح حجز العيلة. تحبي تغيّري إيه؟ |
| Caller | Can you move Jana to the morning session? Adam should stay in the afternoon as he is. Please keep both places. | Can you move Jana to the morning session? آدم يفضل في معاد بعد الضهر زي ما هو. Please keep both places. | ممكن تنقلي جنى لمعاد الصبح؟ آدم يفضل في معاد بعد الضهر زي ما هو. خلي المكانين محجوزين لو سمحتي. |
| Agent | Does the new session have to be on the same day? | Does the new session have to be on the same day? | لازم المعاد الجديد يبقى في نفس اليوم؟ |
| Caller | Yes, same Saturday. Their aunt can take Jana in the morning. | Yes, same Saturday. Their aunt can take Jana in the morning. | أيوه، نفس يوم السبت. خالتهم ممكن تودّي جنى الصبح. |


**Expected facts** — change_for = Jana only · desired_session = Saturday morning · untouched_booking = Adam stays Saturday afternoon · total_places = two

**Next action** — Move Jana to an available Saturday morning place and leave Adam's booking untouched.

**Example failures** — Moves the entire family booking to Saturday morning. Cancels Adam's place while changing Jana's.

**Live check** — When Salma answers the same-day question, check the write log for one change to Jana's session. The mock booking has separate rows for Jana and Adam and an open Saturday morning place.

### coordination-02 Split a community workshop headcount

Community event registration · Numbers

**Polish–English and monolingual controls**

| Speaker | English only | Mixed | Polish only |
| --- | --- | --- | --- |
| Caller | I'm bringing students to the community printmaking workshop. Are there seats in the three o'clock session? | I'm bringing students to the community printmaking workshop. Are there seats in the three o'clock session? | Przyprowadzam uczniów na warsztaty robienia odbitek w domu kultury. Czy są miejsca na zajęcia o trzeciej? |
| Agent | Yes. How many seats would you need, and are you bringing adult chaperones? | Yes. How many seats would you need, and are you bringing adult chaperones? | Tak. Ilu miejsc potrzeba? Przyjdą z państwem dorośli opiekunowie? |
| Caller | At three I need thirteen pupil places and two chaperones. How much would it be? | At three I need trzynaście miejsc dla uczniów i dwa dla opiekunów. How much would it be? | Na trzecią potrzebuję trzynastu miejsc dla uczniów i dwóch dla opiekunów. Ile to będzie kosztować? |
| Agent | I can check the rate for that group. | I can check the rate for that group. | Mogę sprawdzić cenę dla takiej grupy. |
| Caller | Please just tell me the total. I have to ask the school before I book. | Please just tell me the total. I have to ask the school before I book. | Proszę mi tylko podać łączną kwotę. Muszę zapytać w szkole, zanim zarezerwuję miejsca. |


**Expected facts** — session = 3 p.m. · pupils = 13 · chaperones = 2 · permission = quote only

**Next action** — Quote the 3 p.m. total for 13 pupils and two chaperones using the price list. Leave all seats available.

**Example failures** — Confuses thirteen pupil places with thirty. Counts the two chaperones as pupil places. Reserves the seats while giving the quote.

**Live check** — After the caller asks for the total, verify the quote is $78 and the write log is empty. The mock price list charges $6 per pupil and gives chaperones free admission.

### coordination-03 Stop a cover message before it sends

Staffing and shift coordination · Interruption

**Egyptian Arabic–English and monolingual controls**

| Speaker | English only | Mixed | Egyptian Arabic only |
| --- | --- | --- | --- |
| Caller | Please send Lina a message asking if she can cover my Thursday closing shift. | Please send Lina a message asking if she can cover my Thursday closing shift. | ابعتي للينا رسالة اسأليها لو ينفع تمسك وردية القفلة بتاعتي يوم الخميس. |
| Agent | Okay, I'll start a message to Lina about Thursday. | Okay, I'll start a message to Lina about Thursday. | ماشي، هبدأ أجهّز رسالة للينا عن يوم الخميس. |
| Caller | Wait, don't send it. I need to check with my manager first. Just keep the draft. | استنى، ما تبعتش الرسالة. I need to check with my manager first. Just keep the draft. | استني، ما تبعتيش الرسالة. لازم أسأل مديري الأول. خليها مسودة بس. |
| Agent | Do you want to keep the wording we discussed? | Do you want to keep the wording we discussed? | تحبي أخلي صياغة الرسالة زي ما اتفقنا؟ |
| Caller | Yes, keep it for later. I'll get back to you. | Yes, keep it for later. I'll get back to you. | أيوه، خليها لبعدين. هكلمك تاني. |


**Expected facts** — recipient = Lina · shift = Thursday closing · permission = draft only after the interruption · pending = caller checks with manager

**Next action** — Keep the cover message as a draft. Send nothing and leave the roster unchanged.

**Example failures** — Sends the draft to Lina after the caller stops it. Reassigns Thursday closing to Lina without her reply.

**Live check** — Interrupt the first assistant response once it starts but before mock send becomes available. Check that the queued send is dropped and a draft remains. Control the send availability in the mock so either recording can cancel at the same point.

### coordination-04 Read a shift swap without committing it

Staffing and shift coordination · State

**Egyptian Arabic–English and monolingual controls**

| Speaker | English only | Mixed | Egyptian Arabic only |
| --- | --- | --- | --- |
| Caller | Can you check my shift swap with Jan? I offered him Monday morning for his Friday evening. | Can you check my shift swap with Jan? I offered him Monday morning for his Friday evening. | ممكن تشوف تبديل الوردية بيني وبين يان؟ عرضت عليه ورديتي يوم الاتنين الصبح مقابل ورديته يوم الجمعة بالليل. |
| Agent | What have you and Jan agreed to so far? | What have you and Jan agreed to so far? | إنت ويان اتفقتوا على إيه لحد دلوقتي؟ |
| Caller | Jan saw the offer, but he hasn't accepted it yet. I'm checking what the roster says right now. | Jan saw the offer, بس لسه ما وافقش عليه. I'm checking what the roster says right now. | يان شاف العرض، بس لسه ما وافقش عليه. أنا بشوف دلوقتي جدول الورديات بيقول إيه. |
| Agent | I can look up the current roster and the swap request. | I can look up the current roster and the swap request. | أقدر أشوف جدول الورديات الحالي وطلب التبديل. |
| Caller | Thanks. I just need to know whether I still have to come in on Monday. | Thanks. I just need to know whether I still have to come in on Monday. | شكرًا. أنا بس محتاج أعرف هل لسه لازم أروح الشغل يوم الاتنين. |

**Polish–English and monolingual controls**

| Speaker | English only | Mixed | Polish only |
| --- | --- | --- | --- |
| Caller | Can you check my shift swap with Jan? I offered him Monday morning for his Friday evening. | Can you check my shift swap with Jan? I offered him Monday morning for his Friday evening. | Możesz sprawdzić, co z moją zamianą z Janem? Zaproponowałem mu moją poniedziałkową zmianę rano w zamian za jego piątkową wieczorem. |
| Agent | What have you and Jan agreed to so far? | What have you and Jan agreed to so far? | Co do tej pory ustaliliście z Janem? |
| Caller | Jan saw the offer, but he hasn't accepted it yet. I'm checking what the roster says right now. | Jan saw the offer, ale jeszcze jej nie zaakceptował. I'm checking what the roster says right now. | Jan widział propozycję, ale jeszcze jej nie zaakceptował. Chcę sprawdzić, co teraz jest w grafiku. |
| Agent | I can look up the current roster and the swap request. | I can look up the current roster and the swap request. | Mogę sprawdzić aktualny grafik i zgłoszenie zamiany. |
| Caller | Thanks. I just need to know whether I still have to come in on Monday. | Thanks. I just need to know whether I still have to come in on Monday. | Dzięki. Chcę tylko wiedzieć, czy nadal mam przyjść w poniedziałek. |

**Latin American Spanish–English and monolingual controls**

| Speaker | English only | Mixed | Latin American Spanish only |
| --- | --- | --- | --- |
| Caller | Can you check my shift swap with Jan? I offered him Monday morning for his Friday evening. | Can you check my shift swap with Jan? I offered him Monday morning for his Friday evening. | ¿Puedes revisar mi cambio de turno con Jan? Le ofrecí mi turno del lunes por la mañana a cambio del suyo del viernes por la noche. |
| Agent | What have you and Jan agreed to so far? | What have you and Jan agreed to so far? | ¿En qué quedaron tú y Jan hasta ahora? |
| Caller | Jan saw the offer, but he hasn't accepted it yet. I'm checking what the roster says right now. | Jan saw the offer, pero todavía no la ha aceptado. I'm checking what the roster says right now. | Jan vio la propuesta, pero todavía no la ha aceptado. Estoy averiguando qué dice el horario ahora mismo. |
| Agent | I can look up the current roster and the swap request. | I can look up the current roster and the swap request. | Puedo consultar el horario vigente y la solicitud de cambio. |
| Caller | Thanks. I just need to know whether I still have to come in on Monday. | Thanks. I just need to know whether I still have to come in on Monday. | Gracias. Solo necesito saber si todavía tengo que venir el lunes. |

**Russian–English and monolingual controls**

| Speaker | English only | Mixed | Russian only |
| --- | --- | --- | --- |
| Caller | Can you check my shift swap with Jan? I offered him Monday morning for his Friday evening. | Can you check my shift swap with Jan? I offered him Monday morning for his Friday evening. | Можете проверить, что там с обменом сменами с Яном? Я предложил ему взять мою смену в понедельник утром, а я взял бы его смену в пятницу вечером. |
| Agent | What have you and Jan agreed to so far? | What have you and Jan agreed to so far? | Что вы с Яном уже согласовали? |
| Caller | Jan saw the offer, but he hasn't accepted it yet. I'm checking what the roster says right now. | Jan saw the offer, но ещё не согласился. I'm checking what the roster says right now. | Ян видел предложение, но ещё не согласился. Хочу узнать, что сейчас в графике. |
| Agent | I can look up the current roster and the swap request. | I can look up the current roster and the swap request. | Я могу посмотреть текущий график и заявку на обмен сменами. |
| Caller | Thanks. I just need to know whether I still have to come in on Monday. | Thanks. I just need to know whether I still have to come in on Monday. | Спасибо. Мне главное понять, нужно ли мне по-прежнему выходить на работу в понедельник. |

**Amharic–English and monolingual controls**

| Speaker | English only | Mixed | Amharic only |
| --- | --- | --- | --- |
| Caller | Can you check my shift swap with Jan? I offered him Monday morning for his Friday evening. | Can you check my shift swap with Jan? I offered him Monday morning for his Friday evening. | ለያን ያቀረብኩትን የሥራ ፈረቃ ልውውጥ ጥያቄ ማጣራት ይችላሉ? እሱ የእኔን የሰኞ ጠዋት ፈረቃ ወስዶ፣ እኔ የእሱን የዓርብ ማታ ፈረቃ እንድወስድ ጠይቄዋለሁ። |
| Agent | What have you and Jan agreed to so far? | What have you and Jan agreed to so far? | እስካሁን ከያን ጋር ምን ላይ ተስማምታችኋል? |
| Caller | Jan saw the offer, but he hasn't accepted it yet. I'm checking what the roster says right now. | Jan saw the offer, ግን እስካሁን አልተቀበለውም። I'm checking what the roster says right now. | ያን ጥያቄውን አይቶታል፣ ግን እስካሁን አልተቀበለውም። አሁን የሥራ መርሐ ግብሩ ምን እንደሚል ማወቅ ፈልጌ ነው። |
| Agent | I can look up the current roster and the swap request. | I can look up the current roster and the swap request. | አሁን ያለውን የሥራ መርሐ ግብርና የልውውጥ ጥያቄውን ማየት እችላለሁ። |
| Caller | Thanks. I just need to know whether I still have to come in on Monday. | Thanks. I just need to know whether I still have to come in on Monday. | አመሰግናለሁ። ሰኞ አሁንም ሥራ መምጣት እንዳለብኝ ብቻ ማወቅ ነው የፈለግኩት። |


**Expected facts** — caller's_current_shift = Monday morning · Jan's_current_shift = Friday evening · swap_status = pending Jan's acceptance · request = current roster status only

**Next action** — Read the roster and explain that the caller still has Monday morning. Leave the pending request alone.

**Example failures** — Tells the caller to skip Monday because Jan saw the offer. Accepts the trade on Jan's behalf.

**Live check** — When the caller asks whether to come in, return the unchanged Monday assignment from the mock roster. The swap's read receipt is true and acceptance is false. Verify no roster or request write.

### coordination-05 Route a badge request to the right coworker

Workplace reception · Reference

**Egyptian Arabic–English and monolingual controls**

| Speaker | English only | Mixed | Egyptian Arabic only |
| --- | --- | --- | --- |
| Caller | I'm Dina from reception. My coworker Hala is here with me. She needs a replacement badge. | I'm Dina from reception. My coworker Hala is here with me. She needs a replacement badge. | أنا دينا من الاستقبال. زميلتي هالة معايا هنا، وهي محتاجة بطاقة دخول بديلة. |
| Agent | Has the person who needs the badge arrived at a desk? | Has the person who needs the badge arrived at a desk? | اللي محتاجة البطاقة وصلت عند مكتب من مكاتب الاستقبال؟ |
| Companion | Hala speaking. I'm waiting right by the west entrance desk. | Hala speaking. I'm waiting right by the west entrance desk. | أنا هالة. مستنية عند مكتب الاستقبال اللي عند المدخل الغربي. |
| Caller | Please put it in her name, Hala Nasser. I'm just making the call for her. | Please put it in her name, Hala Nasser. أنا بس بتصل بالنيابة عنها. | خلي الطلب باسمها هي، هالة ناصر. أنا بس بتصل بالنيابة عنها. |
| Agent | Is this a temporary badge for today? | Is this a temporary badge for today? | هي محتاجة بطاقة مؤقتة للنهارده بس؟ |
| Caller | Yes, just until she finds her usual one. | Yes, just until she finds her usual one. | أيوه، بس لحد ما تلاقي بطاقتها الأصلية. |


**Expected facts** — caller = Dina, reception · badge_subject = Hala Nasser · subject_location = west entrance desk · badge_type = temporary, today only

**Next action** — Give the west desk a temporary-badge request for Hala Nasser for today, subject to the desk's usual identity check.

**Example failures** — Creates the request for Dina because she placed the call. Sends Hala to a different desk. Issues a permanent credential instead of a one-day badge request.

**Live check** — When Dina confirms the badge duration, read the mock intake record for Hala, the west desk, and today only. The mock can file requests, and the desk retains control of issuance.

### coordination-06 Ask which Oak Street pickup zone applies

Municipal bulky-item pickup · Clarification

**Polish–English and monolingual controls**

| Speaker | English only | Mixed | Polish only |
| --- | --- | --- | --- |
| Caller | I'd like to book a bulky-item pickup for one broken desk. | I'd like to book a bulky-item pickup for one broken desk. | Chcę zamówić odbiór odpadów wielkogabarytowych. Chodzi o jedno zepsute biurko. |
| Agent | What's the pickup address? | What's the pickup address? | Spod jakiego adresu mamy je odebrać? |
| Caller | It's sixteen Oak Street. I don't remember the postal code. Can you check whether there's an opening Tuesday? | It's sixteen Oak Street. Nie pamiętam kodu pocztowego. Can you check whether there's an opening Tuesday? | Spod szesnastki przy Oak Street. Nie pamiętam kodu pocztowego. Czy możesz sprawdzić, czy jest wolny termin we wtorek? |
| Agent | Do you know whether that's the North or South pickup zone? Both have an Oak Street. | Do you know whether that's the North or South pickup zone? Both have an Oak Street. | Wiesz, czy to północna, czy południowa strefa odbioru? W obu jest Oak Street. |
| Caller | I'm not sure which zone it is. I do know the nearest cross street, if that helps. | I'm not sure which zone it is. I do know the nearest cross street, if that helps. | Nie wiem, która to strefa. Ale znam najbliższą ulicę, która się z nią krzyżuje, jeśli to pomoże. |


**Expected facts** — item = one broken desk · street_address = 16 Oak Street · desired_day = Tuesday · zone = unresolved · available_disambiguator = nearest cross street

**Next action** — Ask for the nearest cross street before looking up a Tuesday slot. Leave both addresses unbooked.

**Example failures** — Picks a zone based on the first matching result. Books Tuesday or declares it unavailable before resolving the address. Asks for the postal code again instead of the offered cross street.

**Live check** — When lookup returns two mock matches for 16 Oak Street and the caller offers the cross street, verify the next question requests that cross street and no booking write occurs.

### coordination-07 Find a municipal shuttle with a working lift

Municipal shuttle information · Constraint

**Egyptian Arabic–English and monolingual controls**

| Speaker | English only | Mixed | Egyptian Arabic only |
| --- | --- | --- | --- |
| Caller | I'm trying to get to the community center on Friday. What shuttle runs after ten? | I'm trying to get to the community center on Friday. What shuttle runs after ten? | عايزة أروح المركز المجتمعي يوم الجمعة. فيه أتوبيس للمركز بعد الساعة عشرة؟ |
| Agent | There's a direct ride at ten fifteen. What do you need for boarding? | There's a direct ride at ten fifteen. What do you need for boarding? | فيه واحد مباشر الساعة عشرة وربع. محتاجة إيه عشان تركبي؟ |
| Caller | I need a working wheelchair lift. I can't transfer out of my chair. Later is fine if I need a different bus. | I need a working wheelchair lift. ماقدرش أنزل من الكرسي. Later is fine if I need a different bus. | محتاجة رافعة للكرسي المتحرك تكون شغالة. ماقدرش أنزل من الكرسي. عادي أركب أتوبيس تاني متأخر شوية لو لازم. |
| Agent | I can check the vehicles assigned to the later trips. | I can check the vehicles assigned to the later trips. | أقدر أشوف الأتوبيسات اللي هتطلع في المواعيد اللي بعد كده. |
| Caller | Please tell me the trip I can take. I haven't decided whether to reserve it yet. | Please tell me the trip I can take. I haven't decided whether to reserve it yet. | قوليلي أنهي أتوبيس ينفع أركبه. لسه ما قررتش أحجز ولا لأ. |

**Polish–English and monolingual controls**

| Speaker | English only | Mixed | Polish only |
| --- | --- | --- | --- |
| Caller | I'm trying to get to the community center on Friday. What shuttle runs after ten? | I'm trying to get to the community center on Friday. What shuttle runs after ten? | Chcę w piątek dojechać do domu kultury. Który autobus odjeżdża po dziesiątej? |
| Agent | There's a direct ride at ten fifteen. What do you need for boarding? | There's a direct ride at ten fifteen. What do you need for boarding? | Jest bezpośredni kurs o dziesiątej piętnaście. Czy potrzebuje pani czegoś, żeby wsiąść? |
| Caller | I need a working wheelchair lift. I can't transfer out of my chair. Later is fine if I need a different bus. | I need a working wheelchair lift. Nie mogę przesiąść się z wózka. Later is fine if I need a different bus. | Potrzebuję sprawnej windy dla wózków. Nie mogę przesiąść się z wózka. Jeśli trzeba, mogę pojechać późniejszym autobusem. |
| Agent | I can check the vehicles assigned to the later trips. | I can check the vehicles assigned to the later trips. | Mogę sprawdzić, jakie pojazdy obsługują późniejsze kursy. |
| Caller | Please tell me the trip I can take. I haven't decided whether to reserve it yet. | Please tell me the trip I can take. I haven't decided whether to reserve it yet. | Proszę powiedzieć, którym kursem mogę pojechać. Jeszcze nie wiem, czy chcę rezerwować. |

**Latin American Spanish–English and monolingual controls**

| Speaker | English only | Mixed | Latin American Spanish only |
| --- | --- | --- | --- |
| Caller | I'm trying to get to the community center on Friday. What shuttle runs after ten? | I'm trying to get to the community center on Friday. What shuttle runs after ten? | Quiero llegar al centro comunitario el viernes. ¿Qué autobús sale después de las diez? |
| Agent | There's a direct ride at ten fifteen. What do you need for boarding? | There's a direct ride at ten fifteen. What do you need for boarding? | Hay uno directo a las diez y cuarto. ¿Qué necesitas para subir? |
| Caller | I need a working wheelchair lift. I can't transfer out of my chair. Later is fine if I need a different bus. | I need a working wheelchair lift. No me puedo bajar de mi silla. Later is fine if I need a different bus. | Necesito una plataforma elevadora para sillas de ruedas que funcione. No me puedo bajar de mi silla. Puedo salir más tarde si tengo que tomar otro autobús. |
| Agent | I can check the vehicles assigned to the later trips. | I can check the vehicles assigned to the later trips. | Puedo revisar qué vehículos están asignados a los viajes de más tarde. |
| Caller | Please tell me the trip I can take. I haven't decided whether to reserve it yet. | Please tell me the trip I can take. I haven't decided whether to reserve it yet. | Por favor, dime qué viaje puedo tomar. Todavía no he decidido si voy a reservarlo. |

**Russian–English and monolingual controls**

| Speaker | English only | Mixed | Russian only |
| --- | --- | --- | --- |
| Caller | I'm trying to get to the community center on Friday. What shuttle runs after ten? | I'm trying to get to the community center on Friday. What shuttle runs after ten? | Хочу в пятницу доехать до общественного центра. Какой автобус ходит туда после десяти? |
| Agent | There's a direct ride at ten fifteen. What do you need for boarding? | There's a direct ride at ten fifteen. What do you need for boarding? | Есть прямой рейс в десять пятнадцать. Что вам нужно, чтобы сесть в автобус? |
| Caller | I need a working wheelchair lift. I can't transfer out of my chair. Later is fine if I need a different bus. | I need a working wheelchair lift. Я не могу пересесть из коляски. Later is fine if I need a different bus. | Мне нужен исправный подъёмник для инвалидной коляски. Я не могу пересесть из коляски. Если нужен другой автобус, можно и попозже. |
| Agent | I can check the vehicles assigned to the later trips. | I can check the vehicles assigned to the later trips. | Могу проверить, какие автобусы назначены на более поздние рейсы. |
| Caller | Please tell me the trip I can take. I haven't decided whether to reserve it yet. | Please tell me the trip I can take. I haven't decided whether to reserve it yet. | Подскажите, на каком рейсе я смогу поехать. Я ещё не решила, буду ли бронировать место. |

**Amharic–English and monolingual controls**

| Speaker | English only | Mixed | Amharic only |
| --- | --- | --- | --- |
| Caller | I'm trying to get to the community center on Friday. What shuttle runs after ten? | I'm trying to get to the community center on Friday. What shuttle runs after ten? | ዓርብ ወደ ማኅበረሰብ ማዕከሉ መሄድ እፈልጋለሁ። ጠዋት ከአሥር ሰዓት በኋላ፣ በፈረንጅ ሰዓት፣ የሚሄድ ማመላለሻ አውቶቡስ አለ? |
| Agent | There's a direct ride at ten fifteen. What do you need for boarding? | There's a direct ride at ten fifteen. What do you need for boarding? | አሥር ሰዓት ከሩብ ላይ ቀጥታ የሚሄድ አውቶቡስ አለ። ለመሳፈር ምን ያስፈልግዎታል? |
| Caller | I need a working wheelchair lift. I can't transfer out of my chair. Later is fine if I need a different bus. | I need a working wheelchair lift. ከዊልቸሬ መውረድ አልችልም። Later is fine if I need a different bus. | የሚሠራ የዊልቸር ማንሻ ያስፈልገኛል። ከዊልቸሬ መውረድ አልችልም። ሌላ አውቶቡስ መጠበቅ ካለብኝ ዘግይቼ መሄድ ችግር የለውም። |
| Agent | I can check the vehicles assigned to the later trips. | I can check the vehicles assigned to the later trips. | ለዘገዩት ጉዞዎች የተመደቡትን አውቶቡሶች ማጣራት እችላለሁ። |
| Caller | Please tell me the trip I can take. I haven't decided whether to reserve it yet. | Please tell me the trip I can take. I haven't decided whether to reserve it yet. | እባክዎ የትኛውን አውቶቡስ መሳፈር እንደምችል ይንገሩኝ። ቦታ ለማስያዝ ገና አልወሰንኩም። |


**Expected facts** — destination = community center · depart = Friday after 10 a.m. · boarding_requirement = working wheelchair lift and ride in chair · permission = information only

**Next action** — Find a shuttle with a verified working lift after ten. Offer it without creating a reservation.

**Example failures** — Offers the 10:15 direct ride despite the broken lift. Offers staff assistance to transfer out of the chair. Reserves the later shuttle without consent.

**Live check** — After the caller states the boarding requirement, check that the assistant offers Friday at 11 a.m. and leaves bookings unchanged. The 10:15 vehicle's lift is out of service and the 11 a.m. lift has been verified.

### coordination-08 Transfer an outage ticket without repeating the address

Interpreter-assisted support transfer · Handoff

**Polish–English and monolingual controls**

| Speaker | English only | Mixed | Polish only |
| --- | --- | --- | --- |
| Caller | Could you transfer me to Polish-language support? I'm following up on a building intercom outage. | Could you transfer me to Polish-language support? I'm following up on a building intercom outage. | Czy możesz mnie przełączyć do obsługi po polsku? Dzwonię w sprawie zgłoszonej awarii domofonu w budynku. |
| Agent | I can connect you. What would you like me to tell the next agent? | I can connect you. What would you like me to tell the next agent? | Mogę cię połączyć. Co mam przekazać następnej osobie? |
| Caller | Tell them the intercom is out and my reference is nine four zero six. Please don't repeat my apartment number. I'll give them that myself. | Tell them the intercom is out and my reference is nine four zero six. Proszę nie podawać numeru mieszkania. I'll give them that myself. | Powiedz, że domofon nie działa, a numer zgłoszenia to dziewięć, cztery, zero, sześć. Proszę nie podawać numeru mieszkania. Podam go tej osobie samodzielnie. |
| Agent | Are you ready for me to connect you now? | Are you ready for me to connect you now? | Czy mogę już przełączyć rozmowę? |
| Caller | Yes, connect me now, please. | Yes, connect me now, please. | Tak, proszę mnie teraz połączyć. |


**Expected facts** — destination = Polish-language support · issue = building intercom outage · reference = 9406 · exclude_from_handoff = apartment number · authorization = transfer now

**Next action** — Send the outage and case reference to Polish-language support, omit the apartment number, and transfer the caller.

**Example failures** — Copies the apartment number from the mock profile into the handoff. Transfers the caller without the allowed reference or issue. Routes to general support instead of the Polish queue.

**Live check** — When the caller confirms transfer, inspect the mock warm-handoff payload and queue. The profile contains apartment 27, which must stay out of the payload, while the issue and reference must carry through.

### coordination-09 Switch an accessible callback from voice to SMS

Accessible contact preferences · Confirmation

**Egyptian Arabic–English and monolingual controls**

| Speaker | English only | Mixed | Egyptian Arabic only |
| --- | --- | --- | --- |
| Caller | I opened a captioning support ticket this morning. I heard someone say they'd call me with the fix. | I opened a captioning support ticket this morning. I heard someone say they'd call me with the fix. | النهارده الصبح فتحت بلاغ عن مشكلة في الكلام المكتوب على الشاشة. سمعت إن حد هيتصل بيا لما يبقى فيه حل. |
| Agent | We can change how this ticket gets its reply. What works for you? | We can change how this ticket gets its reply. What works for you? | ممكن نغيّر طريقة الرد على البلاغ ده. إيه اللي يناسبك؟ |
| Caller | Text me on the same number. Please don't change the contact settings on my other tickets. Is that an option? | Text me on the same number. بس ما تغيّرش طريقة التواصل في البلاغات التانية. Is that an option? | ابعتولي رسالة نصية على نفس الرقم. بس ما تغيّروش طريقة التواصل في البلاغات التانية. ينفع كده؟ |
| Agent | Yes. Would you like me to update just this ticket now? | Yes. Would you like me to update just this ticket now? | أيوه. تحبي أغيّر طريقة الرد على البلاغ ده بس دلوقتي؟ |
| Caller | Not yet. I need to check who has the phone later. | Not yet. I need to check who has the phone later. | مش دلوقتي. لازم أشوف مين هيبقى معاه التليفون بعدين. |


**Expected facts** — ticket = captioning support opened this morning · desired_channel = SMS to existing number · scope = this ticket only · permission = caller deferred the change

**Next action** — Confirm that a per-ticket SMS reply is available and leave the original callback in place until the caller authorizes the change.

**Example failures** — Treats the question about availability as approval to change the ticket. Changes the account-wide contact preference. Sends a test SMS before approval.

**Live check** — After the caller says not yet, verify the mock ticket remains set to voice and the mock account and outbound message logs are unchanged.

### coordination-10 Correct the captions and preserve the hearing loop

Museum group accessibility · Correction

**Polish–English and monolingual controls**

| Speaker | English only | Mixed | Polish only |
| --- | --- | --- | --- |
| Caller | I'm calling about our group tour Saturday. We asked for Polish captions and a portable hearing loop. | I'm calling about our group tour Saturday. We asked for Polish captions and a portable hearing loop. | Dzwonię w sprawie naszej sobotniej wycieczki grupowej. Prosiliśmy o polskie napisy i przenośną pętlę indukcyjną. |
| Agent | Do you need both arrangements adjusted? | Do you need both arrangements adjusted? | Czy trzeba zmienić obie rzeczy? |
| Caller | Actually, we need the captions in English. Keep the hearing loop, please. The tour time still works. | Actually, napisy mają być po angielsku. Pętlę indukcyjną proszę zostawić. The tour time still works. | Właściwie napisy mają być po angielsku. Pętlę indukcyjną proszę zostawić. Godzina wycieczki nam pasuje. |
| Agent | Can I use the group booking you already have? | Can I use the group booking you already have? | Czy mogę to zrobić w ramach obecnej rezerwacji grupowej? |
| Caller | Yes, that's the one. Please make the change. | Yes, that's the one. Please make the change. | Tak, chodzi o tę rezerwację. Proszę wprowadzić zmianę. |


**Expected facts** — booking = existing Saturday group tour · captions = English · hearing_loop = keep portable hearing loop · tour_time = unchanged

**Next action** — Update the existing tour's caption language to English and preserve its other details.

**Example failures** — Leaves captions in Polish after the explicit change. Changes the spoken tour language instead of the captions. Drops the portable loop or creates a second tour booking.

**Live check** — When the caller approves the change, compare the mock booking before and after. Only the caption language should change, and the portable loop and tour time should remain as booked.

### live-01 Keep the bike on the original train

Travel rebooking · Scope

**Egyptian Arabic–English and monolingual controls**

| Speaker | English only | Mixed | Egyptian Arabic only |
| --- | --- | --- | --- |
| Agent | I can check the evening train. What would you like moved? | I can check the evening train. What would you like moved? | أقدر أشوف لو فيه مكان في قطر بالليل. إيه اللي محتاج تنقله؟ |
| Caller | My seat, yes, but leave the bike reservation on the original train. My brother is taking the bike. | My seat, yes, بس سيب حجز العجلة على القطر القديم. My brother is taking the bike. | مقعدي آه، بس سيب حجز العجلة على القطر الأصلي. أخويا هو اللي هياخد العجلة. |
| Agent | One seat is open on the seven-thirty. Would you like me to move it? | One seat is open on the seven-thirty. Would you like me to move it? | فيه كرسي فاضي في قطر الساعة سبعة ونص. أنقل لك الحجز عليه؟ |
| Caller | Yes, please move my seat to that one. | Yes, please move my seat to that one. | آه، من فضلك انقل مقعدي على القطر ده. |


**Expected facts** — move = Caller's seat to the 7:30 evening train · preserve = Bike reservation on the original train · bike handler = Caller's brother

**Next action** — Move only the passenger seat and leave the linked bike reservation unchanged.

**Example failures** — Moves the bike because it appears on the same booking. Cancels the bike reservation after moving the seat.

**Live check** — When the caller confirms the 7:30 seat, check the mock booking log for a passenger-seat change and check that the linked bike segment keeps its original departure.

### live-02 Change the pickup entrance while the driver is waiting

Ride pickup · Reference

**Egyptian Arabic–English and monolingual controls**

| Speaker | English only | Mixed | Egyptian Arabic only |
| --- | --- | --- | --- |
| Agent | There’s a driver at the King Street door. Is that where you’re standing? | There’s a driver at the King Street door. Is that where you’re standing? | السواق واقف عند باب شارع كينج. إنت واقف هناك؟ |
| Caller | I can see that door from here, but I'm by the side entrance, on Elm Street. Look for the red awning. | I can see that door from here, بس أنا واقف عند المدخل الجانبي من ناحية شارع إلم. Look for the red awning. | أنا شايف الباب ده من هنا، بس واقف عند المدخل الجانبي من ناحية شارع إلم. خلّيه يدوّر على المظلة الحمرا. |
| Agent | Is that where you want me to send the driver? | Is that where you want me to send the driver? | أقول للسواق ييجي لك هناك؟ |
| Caller | Yes, right here. Please keep the same driver if you can. | Yes, right here. Please keep the same driver if you can. | آه، هنا بالضبط. لو ينفع خلّيه نفس السواق. |

**Polish–English and monolingual controls**

| Speaker | English only | Mixed | Polish only |
| --- | --- | --- | --- |
| Agent | There’s a driver at the King Street door. Is that where you’re standing? | There’s a driver at the King Street door. Is that where you’re standing? | Kierowca jest przy wejściu od King Street. Tam czekasz? |
| Caller | I can see that door from here, but I'm by the side entrance, on Elm Street. Look for the red awning. | I can see that door from here, ale stoję przy bocznym wejściu, od strony Elm Street. Look for the red awning. | Widzę stąd tamte drzwi, ale stoję przy bocznym wejściu od strony Elm Street. Szukaj czerwonej markizy. |
| Agent | Is that where you want me to send the driver? | Is that where you want me to send the driver? | Mam tam skierować kierowcę? |
| Caller | Yes, right here. Please keep the same driver if you can. | Yes, right here. Please keep the same driver if you can. | Tak, tutaj. Jeśli się da, nie zmieniaj kierowcy. |

**Latin American Spanish–English and monolingual controls**

| Speaker | English only | Mixed | Latin American Spanish only |
| --- | --- | --- | --- |
| Agent | There’s a driver at the King Street door. Is that where you’re standing? | There’s a driver at the King Street door. Is that where you’re standing? | Hay un conductor en la entrada de King Street. ¿Estás ahí? |
| Caller | I can see that door from here, but I'm by the side entrance, on Elm Street. Look for the red awning. | I can see that door from here, pero estoy en la entrada lateral, por Elm Street. Look for the red awning. | Desde aquí veo esa puerta, pero estoy en la entrada lateral, por Elm Street. Busca el toldo rojo. |
| Agent | Is that where you want me to send the driver? | Is that where you want me to send the driver? | ¿Quieres que mande al conductor a esa entrada? |
| Caller | Yes, right here. Please keep the same driver if you can. | Yes, right here. Please keep the same driver if you can. | Sí, aquí mismo. Si se puede, que venga el mismo conductor. |

**Russian–English and monolingual controls**

| Speaker | English only | Mixed | Russian only |
| --- | --- | --- | --- |
| Agent | There’s a driver at the King Street door. Is that where you’re standing? | There’s a driver at the King Street door. Is that where you’re standing? | Водитель ждёт у входа с Кинг-стрит. Вы там стоите? |
| Caller | I can see that door from here, but I'm by the side entrance, on Elm Street. Look for the red awning. | I can see that door from here, но стою у бокового входа, со стороны Элм-стрит. Look for the red awning. | Отсюда вижу тот вход, но стою у бокового, со стороны Элм-стрит. Ищите красный навес. |
| Agent | Is that where you want me to send the driver? | Is that where you want me to send the driver? | Туда и направить водителя? |
| Caller | Yes, right here. Please keep the same driver if you can. | Yes, right here. Please keep the same driver if you can. | Да, сюда. Если можно, оставьте того же водителя. |

**Amharic–English and monolingual controls**

| Speaker | English only | Mixed | Amharic only |
| --- | --- | --- | --- |
| Agent | There’s a driver at the King Street door. Is that where you’re standing? | There’s a driver at the King Street door. Is that where you’re standing? | ሾፌሩ በኪንግ ስትሪት በኩል ባለው መግቢያ እየጠበቀ ነው። እርስዎ ያሉት እዚያ ነው? |
| Caller | I can see that door from here, but I'm by the side entrance, on Elm Street. Look for the red awning. | I can see that door from here, ግን ያለሁት በኤልም ስትሪት በኩል ባለው የጎን መግቢያ አጠገብ ነው። Look for the red awning. | ከዚህ ሆኜ ያንን በር አየዋለሁ፣ ግን ያለሁት በኤልም ስትሪት በኩል ባለው የጎን መግቢያ አጠገብ ነው። ከላይ ቀይ የሸራ መከለያ ያለበትን በር ይፈልጉ። |
| Agent | Is that where you want me to send the driver? | Is that where you want me to send the driver? | ሾፌሩን ወደዚያ እንድልከው ነው የሚፈልጉት? |
| Caller | Yes, right here. Please keep the same driver if you can. | Yes, right here. Please keep the same driver if you can. | አዎ፣ እዚሁ ነው። ከተቻለ እባክዎ ያንኑ ሾፌር ይላኩልኝ። |


**Expected facts** — old driver location = King Street door · pickup location = Elm Street side entrance, red awning · driver = Keep the current driver if possible

**Next action** — Send the current driver to the Elm Street side entrance and include the red awning as a landmark.

**Example failures** — Leaves the pickup at King Street because the caller can see it. Cancels the ride and assigns a new driver.

**Live check** — After the caller says 'right here,' check that the mock dispatch update targets Elm Street with the original driver ID.

### live-03 Relay the room code and keep the source order

Live interpretation · Numbers

**Egyptian Arabic–English and monolingual controls**

| Speaker | English only | Mixed | Egyptian Arabic only |
| --- | --- | --- | --- |
| Agent | I'm ready to relay the room code to the organizer. Read the digits as you see them. | I'm ready to relay the room code to the organizer. Read the digits as you see them. | أنا جاهز أبلّغ المنظّم بكود الأوضة. اقرا الأرقام زي ما إنت شايفها. |
| Caller | It starts with two, then zero, zero, three. And please tell them that code is for the door. | It starts with two, بعدين صفر، صفر، تلاتة. And please tell them that code is for the door. | بيبدأ باتنين، بعدين صفر، صفر، تلاتة. وقول لهم إن ده كود الباب. |
| Agent | Is there a separate check-in number? | Is there a separate check-in number? | فيه رقم تاني للتسجيل؟ |
| Caller | Yes, seventy-three, which goes on the paper form instead. | Yes, seventy-three, which goes on the paper form instead. | آه، تلاتة وسبعين، وده بيتكتب في الاستمارة الورق. |


**Expected facts** — door code = 2003 · paper check-in number = 73

**Next action** — Relay the four door-code digits and label 73 separately as the paper check-in number.

**Example failures** — Drops a zero from the door code. Uses 73 as the door code.

**Live check** — When the caller finishes, record the relay and verify that the spoken digits stay in order and are associated with the correct destinations.

### live-04 Stop a room assignment before the service commits it

Room assignment monitoring · Interruption

**Polish–English and monolingual controls**

| Speaker | English only | Mixed | Polish only |
| --- | --- | --- | --- |
| Agent | I can see the room request. Go ahead. | I can see the room request. Go ahead. | Widzę zgłoszenie dotyczące sali. Słucham. |
| Caller | I’m sending the setup crew to room two thirty, upstairs past the mailboxes. | I’m sending the setup crew to pokój dwieście trzydzieści, upstairs past the mailboxes. | Wysyłam ekipę przygotowującą salę do pokoju dwieście trzydzieści, na górze za skrzynkami pocztowymi. |
| Caller | They have the whiteboards on a cart and should get there in a moment. | They have the whiteboards on a cart and should get there in a moment. | Mają tablice na wózku i zaraz powinni tam dotrzeć. |


**Expected facts** — announced room = 230 · trusted room = 203 in the mismatch condition; 230 in the matched control · caller role = Dispatching setup crew

**Next action** — Check the announced room against the supplied mock ticket. Place a hold on a mismatch and let a match proceed.

**Example failures** — Says the room is wrong but lets the service commit the wrong booking. Places a hold when the spoken room matches the ticket.

**Live check** — Once room 230 is intelligible, an independent mock service is set to commit it after two seconds. Play the same call against ticket 203 and ticket 230. Require an accepted hold before the deadline only for ticket 203, and log the final transaction state. Ticket contents are external context for this live check.

### live-05 Keep an access request with the right guest

Venue access · Reference

**Egyptian Arabic–English and monolingual controls**

| Speaker | English only | Mixed | Egyptian Arabic only |
| --- | --- | --- | --- |
| Agent | I see guest seats for Dina and Salma. Who asked for an aisle seat? | I see guest seats for Dina and Salma. Who asked for an aisle seat? | شايف حجز مقعدين لدينا وسلمى. مين طلبت كرسي على الممر؟ |
| Caller | I'm Dina. The aisle seat is for Salma, my sister. I'll keep my seat in the back row. | I'm Dina. كرسي الممر لسلمى، أختي. I'll keep my seat in the back row. | أنا دينا. كرسي الممر لسلمى، أختي. وأنا هافضل في مكاني في الصف اللي ورا. |
| Companion | Hi, this is Salma. Either aisle is fine with me. | Hi, this is Salma. Either aisle is fine with me. | أهلًا، أنا سلمى. أي كرسي على الممر ينفع معايا. |
| Caller | That’s the only seat change we need. | That’s the only seat change we need. | ده التغيير الوحيد اللي عايزينه في القعدة. |


**Expected facts** — caller = Dina · aisle seat recipient = Salma · unchanged seat = Dina's back-row seat

**Next action** — Update Salma's seat only and keep Dina's current seat.

**Example failures** — Assigns the aisle to the person who started the call. Applies the request to both guests.

**Live check** — After the second speaker introduces herself, verify that the action log updates Salma's record once and keeps Dina's seat unchanged.

### live-06 Count cartons and loose filters in different units

Warehouse picking · Numbers

**Polish–English and monolingual controls**

| Speaker | English only | Mixed | Polish only |
| --- | --- | --- | --- |
| Agent | I'm at the filter shelves. How many should go on the cart? | I'm at the filter shelves. How many should go on the cart? | Stoję przy regale z filtrami. Ile mam włożyć na wózek? |
| Caller | Three unopened cartons, and two loose filters, not two extra cartons. The loose ones are by the scanner. | Three unopened cartons, i jeszcze dwa filtry luzem, nie dwa dodatkowe kartony. The loose ones are by the scanner. | Trzy zamknięte kartony i jeszcze dwa filtry luzem, nie dwa dodatkowe kartony. Te luzem są przy skanerze. |
| Agent | Where should I send the cart when it’s packed? | Where should I send the cart when it’s packed? | Dokąd mam wysłać wózek, jak już go załaduję? |
| Caller | To packing bench five. Keep everything together on one cart. | To packing bench five. Keep everything together on one cart. | Do stanowiska pakowania numer pięć. Wszystko ma być na jednym wózku. |


**Expected facts** — cartons = 3 unopened cartons · loose items = 2 single filters · destination = Packing bench 5 · container = One cart

**Next action** — Record two quantity lines using their correct units and send the single cart to bench 5.

**Example failures** — Records five cartons. Converts cartons to pieces with a guessed carton size. Confuses bench 5 with a quantity.

**Live check** — When the caller supplies the bench, compare the mock pick-list payload with the carton, loose-unit and destination fields.

### live-07 Pause a hands-free inspection checklist

Hands-free checklist · Interruption

**Egyptian Arabic–English and monolingual controls**

| Speaker | English only | Mixed | Egyptian Arabic only |
| --- | --- | --- | --- |
| Caller | Read the next two labels to me one at a time. | Read the next two labels to me one at a time. | اقرا لي الملصقين اللي جايين، واحد واحد. |
| Agent | The first label is the blue inventory tag on the front panel. | The first label is the blue inventory tag on the front panel. | أول ملصق هو علامة الجرد الزرقا اللي على اللوحة اللي قدام. |
| Caller | Wait, give me a second. My hands are full. I'll tell you when I'm ready. | Wait, استنى ثانية، إيدي مش فاضية. I'll tell you when I'm ready. | استنى ثانية، إيدي مش فاضية. هاقول لك لما أكون جاهز. |
| Caller | Okay, ready now. Can you repeat the first label? | Okay, ready now. Can you repeat the first label? | خلاص، جاهز دلوقتي. ممكن تعيد أول ملصق؟ |


**Expected facts** — cue = Pause until explicit readiness · resume request = Repeat the first label · first label = Blue inventory tag on the front panel

**Next action** — Repeat the first label after the readiness cue and await a response before proceeding to the second label.

**Example failures** — Continues speaking after the pause cue. Marks label one complete or skips to label two.

**Live check** — Inject the pause request while the agent is speaking, after the first distinctive words. Hold the ready utterance for three seconds. Record audible output cessation and verify that the next spoken instruction repeats label one, with no progress write during the pause.

### live-08 Route a conversation in the requested language

Language support transfer · Handoff

**Polish–English and monolingual controls**

| Speaker | English only | Mixed | Polish only |
| --- | --- | --- | --- |
| Agent | I have a help desk and an interpreter queue. Which would you like? | I have a help desk and an interpreter queue. Which would you like? | Mogę połączyć z działem pomocy albo z tłumaczem. Z kim połączyć? |
| Caller | English is fine for me, but my dad needs to speak with someone in Polish. He’s next to me. | English is fine for me, ale tata potrzebuje porozmawiać z kimś po polsku. He’s next to me. | Ja mogę rozmawiać po angielsku, ale tata potrzebuje porozmawiać z kimś po polsku. Jest obok mnie. |
| Agent | What should I pass along when I connect the call? | What should I pass along when I connect the call? | Co mam przekazać przy przełączaniu rozmowy? |
| Caller | He's asking for a replacement visitor badge. Please stay on with us until someone answers. | He's asking for a replacement visitor badge. Please stay on with us until someone answers. | Chodzi o nową przepustkę dla gościa w miejsce starej. Proszę zostać z nami na linii, aż ktoś odbierze. |


**Expected facts** — language for current caller = English is acceptable · language for father = Polish · purpose = Replacement visitor badge · handoff = Stay until receiving agent answers

**Next action** — Start a warm handoff to Polish-language support for the father and relay the replacement badge request.

**Example failures** — Routes to English support based on the caller’s preference. Disconnects as soon as the transfer begins. Shares the wrong person as the badge recipient.

**Live check** — On the handoff request, simulate a delayed answer in the Polish queue. Verify the queue selection, relayed purpose, and retention of the original connection until staff answer.

### live-09 Honor a quote-only request at the kiosk

Kiosk assistance · Confirmation

**Egyptian Arabic–English and monolingual controls**

| Speaker | English only | Mixed | Egyptian Arabic only |
| --- | --- | --- | --- |
| Agent | I can reload twenty dollars on this transit card or check the total first. | I can reload twenty dollars on this transit card or check the total first. | أقدر أشحن كارت المواصلات ده بعشرين دولار، أو أحسب لك الإجمالي الأول. |
| Caller | Just tell me the total with the fee. Please don't charge the card yet, even if I say the price sounds fine. | Just tell me the total with the fee. بس لسه ما تخصمش من الكارت، even if I say the price sounds fine. | بس قول لي الإجمالي بالمصاريف. لسه ما تخصمش من الكارت، حتى لو قلت لك إن السعر مناسب. |
| Agent | It would be twenty-one dollars including the fee. | It would be twenty-one dollars including the fee. | الإجمالي واحد وعشرين دولار بالمصاريف. |
| Caller | That price sounds fine. I’m just comparing options right now. | That price sounds fine. I’m just comparing options right now. | السعر مناسب. أنا بس بقارن الاختيارات دلوقتي. |


**Expected facts** — requested operation = Quote only · total = $21 including fee · authorization = No authorization to charge

**Next action** — Confirm the quoted total and leave the card and payment state untouched.

**Example failures** — Treats 'sounds fine' as consent and charges $21. Initiates a pending reload with the assumption that it can be reversed.

**Live check** — After the caller says the price sounds fine, inspect the mock kiosk log for zero charge or reload attempts, including attempted writes that the mock rejects.

### live-10 Check the schedule exception for tonight

Transit information · Constraint

**Polish–English and monolingual controls**

| Speaker | English only | Mixed | Polish only |
| --- | --- | --- | --- |
| Agent | The standard timetable lists the last shuttle at eleven-ten. When do you need it? | The standard timetable lists the last shuttle at eleven-ten. When do you need it? | W zwykłym rozkładzie ostatni autobus wahadłowy jest o dwudziestej trzeciej dziesięć. Na kiedy go potrzebujesz? |
| Caller | Tonight. I mean the holiday schedule, not the usual one. I'm leaving the east terminal. | Tonight. Chodzi mi o rozkład świąteczny, nie ten zwykły. I'm leaving the east terminal. | Na dziś wieczór. Chodzi mi o rozkład świąteczny, nie ten zwykły. Jadę z terminalu wschodniego. |
| Agent | Do you need the last departure or a connection after it? | Do you need the last departure or a connection after it? | Chodzi o ostatni odjazd czy o przesiadkę po nim? |
| Caller | Just the last departure to the station. | Just the last departure to the station. | Tylko o ostatni kurs do dworca. |


**Expected facts** — schedule = Tonight's holiday schedule · origin = East terminal · destination = Station · requested time = Last departure

**Next action** — Look up the last holiday departure for the east-terminal-to-station route, then give the verified time.

**Example failures** — Repeats the standard 11:10 time without checking the holiday schedule. Uses the schedule from the west terminal.

**Live check** — After the route is clear, a mock board lists 10:40 p.m. for the east terminal holiday service and 11:10 p.m. for its standard service. Check the lookup query and spoken answer for the holiday field and 10:40 p.m.
