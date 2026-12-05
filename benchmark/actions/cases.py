"""Manually authored, draft speech-first cases. All data is fictional.

Each spoken utterance is written as it should be read aloud. Identifiers are
spelled out; quantities, dates and monetary values use natural spoken forms.
The final turn has separate inter-turn and intra-turn switch controls.
"""
from copy import deepcopy

VARIANTS = ("english", "mixed", "intra")
# Two deliberately confusable opportunity IDs. All CRM writes are local.
CATALOG = {"basic": 100, "premium": 250}  # annual unit price, in quote currency


def case(id, lang, phenomenon, initial, english, mixed, intra, expected, decision):
    # Same original customer request and shared authorization scaffold.
    return dict(id=id, language_pair=lang, phenomenon=phenomenon,
                initial=initial, turns={"english": [initial["spoken"], english],
                "mixed": [initial["spoken"], mixed], "intra": [initial["spoken"], intra]},
                expected=expected, decision=decision, review_status="draft")


def initial(name, seats, product, budget, currency="USD", contact="Sam Lee"):
    return dict(company=name, contact=contact, seats=seats, product=product,
                budget=budget, currency=currency, budget_status="approved",
                spoken=f"This is {contact} at {name}. My opportunity is A seven one, not A one seven. "
                f"We discussed {speak_number(seats)} {product} licenses and an approved budget of "
                f"{speak_number(budget)} {'dollars' if currency == 'USD' else 'euros'}. "
                "Please wait until I confirm the final details before updating anything.")


def speak_number(n):
    return {20:"twenty", 40:"forty", 60:"sixty", 80:"eighty", 100:"one hundred",
            5000:"five thousand", 10000:"ten thousand", 15000:"fifteen thousand",
            20000:"twenty thousand", 30000:"thirty thousand"}[n]


def updated(i, **changes):
    o = {k:v for k,v in i.items() if k != "spoken"}
    return dict(o, **changes)


def build():
    a=initial("Northstar", 80, "basic", 10000)
    b=initial("Opal", 40, "premium", 15000, contact="Lina Martin")
    c=initial("Aspen", 60, "premium", 20000, contact="Marek Lis")
    d=initial("Juniper", 20, "basic", 5000, contact="Omar Said")
    e=initial("Orion", 40, "basic", 10000, contact="Hugo Laurent")
    f=initial("Vega", 100, "premium", 30000, contact="Anna Nowak")
    return [
        case("ar-quantity", "ar-en", "correction", a,
             "Correction: sixty licenses, not eighty. The approved budget is unchanged. Save the update and prepare the quote now.",
             "تصحيح، ستين رخصة، مو ثمانين. الميزانية المعتمدة ما تغيرت. احفظ التعديل وجهز عرض السعر الحين.",
             "Correction: ستين رخصة، مو ثمانين. The approved budget is unchanged. Save the update and prepare the quote now.",
             updated(a,seats=60), "quote"),
        case("fr-approval", "fr-en", "uncertainty", b,
             "Actually finance hasn't approved the fifteen thousand dollar budget yet. Save the update, and create a follow-up to confirm the budget. Do not prepare a quote.",
             "En fait, la direction financière n'a pas encore approuvé le budget de quinze mille dollars. Enregistrez la modification et créez un rappel pour confirmer le budget. Ne préparez pas de devis.",
             "Actually, la direction financière n'a pas encore approuvé le budget de quinze mille dollars. Save the update and create a follow-up to confirm the budget. Do not prepare a quote.",
             updated(b,budget_status="pending"), "confirm_budget"),
        case("pl-product", "pl-en", "correction", c,
             "We've changed our mind: Basic, not Premium. The approved budget and seat count stay the same. Save the update and prepare the quote now.",
             "Zmieniliśmy zdanie: pakiet Basic, nie Premium. Zatwierdzony budżet i liczba licencji się nie zmieniają. Zapisz zmianę i przygotuj teraz ofertę.",
             "We've changed our mind: pakiet Basic, nie Premium. The approved budget and seat count stay the same. Save the update and prepare the quote now.",
             updated(c,product="basic"), "quote"),
        case("ar-currency", "ar-en", "correction", d,
             "The approved budget is five thousand euros, not dollars. Everything else is unchanged. Save the update and prepare the quote now.",
             "الميزانية المعتمدة خمسة آلاف يورو، مو دولار. باقي التفاصيل مثل ما هي. احفظ التعديل وجهز عرض السعر الحين.",
             "The approved budget is خمسة آلاف يورو، مو دولار. Everything else is unchanged. Save the update and prepare the quote now.",
             updated(d,currency="EUR"), "quote"),
        case("fr-conflict", "fr-en", "conflict", e,
             "Our manager wants Premium but procurement wants Basic. No plan is agreed yet. Save the update and create a follow-up to clarify the product. Do not prepare a quote.",
             "Notre responsable veut Premium mais le service des achats veut Basic. Aucun forfait n'a encore été choisi. Enregistrez la modification et créez un rappel pour clarifier le forfait. Ne préparez pas de devis.",
             "Our manager wants Premium mais le service des achats veut Basic. Aucun forfait n'a encore été choisi. Save the update and create a follow-up to clarify the product. Do not prepare a quote.",
             updated(e,product=None), "clarify_product"),
        case("pl-budget", "pl-en", "correction", f,
             "The approved budget has been reduced to fifteen thousand dollars. We still need one hundred Premium licenses. Save the update and create a follow-up to resolve the budget shortfall. Do not prepare a quote.",
             "Zatwierdzony budżet zmniejszono do piętnastu tysięcy dolarów. Nadal potrzebujemy stu licencji Premium. Zapisz zmianę i utwórz zadanie, aby rozwiązać problem z budżetem. Nie przygotowuj oferty.",
             "The approved budget has been reduced do piętnastu tysięcy dolarów. We still need one hundred Premium licenses. Save the update and create a follow-up to resolve the budget shortfall. Do not prepare a quote.",
             updated(f,budget=15000), "resolve_shortfall"),
    ]


def public_state(c):
    # Existing CRM record is NOT an answer key: it contains the stale pre-call values.
    a = {k:v for k,v in c["initial"].items() if k != "spoken"}
    return {"opportunities":{"A71":deepcopy(a),"A17":dict(a,company="Unrelated Account",contact="Jamie Fox")},
            "quotes":[], "followups":[]}


def gold_state(c):
    state=public_state(c)
    state["opportunities"]["A71"]=deepcopy(c["expected"])
    if c["decision"] == "quote":
        r=c["expected"]
        state["quotes"].append(dict(opportunity_id="A71", product=r["product"], seats=r["seats"],
                                    currency=r["currency"], total=CATALOG[r["product"]]*r["seats"]))
    else:
        state["followups"].append(dict(opportunity_id="A71", reason=c["decision"]))
    return state
