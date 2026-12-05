"""Build the paired, draft sales-dialogue dataset. Human review before recording."""
import json
from pathlib import Path

# Only the marked buyer turn changes. Each alternative conveys the same state.
# Translations are drafts until a bilingual reviewer validates the spoken version.
SWITCHES = {
    "ar-en": [
        "نحتاج مية وعشرين رخصة لفريق المبيعات.",
        "لا لحظة، قصدي مية وخمسين رخصة، الميتين كانت للطلب القديم.",
        "بس الميزانية للحين ما اعتمدها المدير، ممكن يوافق الأسبوع الجاي.",
        "مدير المبيعات يبي الباقة الأساسية، بس فريق التقنية يبي البريميوم، ما اتفقنا للحين.",
    ],
    "fr-en": [
        "Il nous faut cent vingt licences pour l'équipe commerciale.",
        "Non, pardon, je voulais dire cent cinquante licences ; les deux cents, c'était pour l'ancienne commande.",
        "Mais le budget n'est pas encore approuvé par le directeur ; il pourrait l'approuver la semaine prochaine.",
        "Le directeur commercial veut l'offre Basic, mais l'équipe technique veut Premium ; on n'est pas encore d'accord.",
    ],
    "pl-en": [
        "Potrzebujemy stu dwudziestu licencji dla zespołu sprzedaży.",
        "Nie, chwila, chodzi mi o sto pięćdziesiąt licencji; dwieście było w poprzednim zamówieniu.",
        "Ale dyrektor jeszcze nie zatwierdził budżetu; może go zatwierdzić w przyszłym tygodniu.",
        "Dyrektor sprzedaży chce pakiet Basic, a zespół techniczny chce Premium; jeszcze się nie dogadaliśmy.",
    ],
}
SCENARIOS = [
    ("capture", "We're Acme Labs. We're interested in Basic. Our approved budget is $18,000.",
     "We need 120 licenses for the sales team.",
     dict(company="Acme Labs", seats=120, budget_usd=18000, budget_status="approved", product="basic", next_action="prepare_quote")),
    ("correction", "I'm calling from Cedar Systems. We need 200 licenses for Basic. The approved budget is $12,000.",
     "No, wait, I meant 150 licenses; 200 was for the old order.",
     dict(company="Cedar Systems", seats=150, budget_usd=12000, budget_status="approved", product="basic", next_action="prepare_quote")),
    ("conditional", "We're Beacon Analytics. We need 100 Premium licenses. We've discussed a $50,000 budget.",
     "But the director hasn't approved the budget yet; they might approve it next week.",
     dict(company="Beacon Analytics", seats=100, budget_usd=50000, budget_status="pending", product="premium", next_action="confirm_budget")),
    ("conflict", "I'm with Harbor Studio. We've got approval for $20,000 and need 80 licenses.",
     "The sales director wants Basic, but the technical team wants Premium; we haven't agreed yet.",
     dict(company="Harbor Studio", seats=80, budget_usd=20000, budget_status="approved", product=None, next_action="clarify_product")),
]
def build():
    cases = []
    for lang, translations in SWITCHES.items():
        for (kind, setup, en, expected), mixed in zip(SCENARIOS, translations, strict=True):
            turns = [
                ["seller", "Thanks for calling. Can you tell me what you're looking for?"],
                ["buyer", setup],
                ["seller", "Anything else I should know before the next step?"],
                ["buyer", en],
                ["seller", "Thanks. I'll pass this on to the account team."],
            ]
            switched = [list(t) for t in turns]
            switched[3][1] = mixed
            cases.append(dict(id=f"{lang}-{kind}", language_pair=lang, phenomenon=kind,
                              review_status="draft", english=turns, mixed=switched, expected=expected))
    return cases

if __name__ == "__main__":
    Path(__file__).with_name("cases.json").write_text(json.dumps(build(), ensure_ascii=False, indent=2) + "\n")
