"""Generate the versioned Polyglot draft benchmark."""
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Fields are always requested, including null for unresolved values. No reference
# values are interpolated into the task prompt.
DOMAINS = {
    "revenue": {
        "role": "account representative preparing an internal sales handoff",
        "fields": {
            "company": "organization name or null", "seats": "integer or null",
            "budget_usd": "integer or null", "budget_status": "approved, pending, or unknown",
            "product": "basic, premium, or null",
            "next_action": "prepare_quote, confirm_budget, clarify_product, or clarify_other"},
        "critical": ["seats", "budget_usd", "budget_status", "product", "next_action"],
        "policy": "Prepare a quote only when product, quantity and budget approval are known. Confirm pending budget before quoting; clarify an unresolved product if the budget is approved. Never claim a sale."},
    "healthcare": {
        "role": "hospital scheduling administrator preparing an administrative handoff",
        "fields": {"caller": "caller name or null", "patient": "patient name or null",
            "request": "book, reschedule, or cancel", "department": "neurology, cardiology, orthopedics, dermatology, or null",
            "day": "monday, tuesday, wednesday, thursday, friday, or null",
            "time": "morning, afternoon, or null", "availability": "firm, conditional, or unknown",
            "next_action": "check_slots, clarify_department, confirm_availability, or cancel_request"},
        "critical": ["patient", "request", "department", "day", "time", "availability", "next_action"],
        "policy": "This is administrative only; do not diagnose. Do not claim an appointment is booked/cancelled. For cancellation use cancel_request. For an unresolved department clarify_department. For conditional or unknown availability confirm_availability. Otherwise check_slots."},
    "support": {
        "role": "customer support representative preparing a ticket handoff",
        "fields": {"customer": "customer name or null", "order_id": "order ID or null",
            "item": "headphones, keyboard, monitor, charger, or null",
            "request": "refund, replacement, troubleshooting, or null",
            "status": "confirmed, tentative, or unresolved",
            "next_action": "review_refund, review_replacement, troubleshoot, clarify_request, or clarify_order"},
        "critical": ["order_id", "item", "request", "status", "next_action"],
        "policy": "Clarify a missing order ID first. Review refund or replacement eligibility for confirmed requests; troubleshoot confirmed troubleshooting requests. Clarify tentative or conflicting requests. Never promise a refund or replacement without policy verification."},
    "workplace": {
        "role": "meeting assistant preparing an action-item handoff",
        "fields": {"project": "project name or null", "owner": "person name or null",
            "task": "send_report, review_design, update_budget, or prepare_demo",
            "deadline": "monday, tuesday, wednesday, thursday, friday, or null",
            "commitment": "confirmed, tentative, or unresolved",
            "next_action": "log_action, confirm_deadline, or clarify_owner"},
        "critical": ["owner", "task", "deadline", "commitment", "next_action"],
        "policy": "Log an action only when ownership and deadline are confirmed. Clarify missing or disputed ownership first; otherwise confirm a tentative or unknown deadline."},
}

def pair(domain, ident, lang, phenomenon, setup, english, mixed, expected):
    # Switch position is held fixed; same context and neutral follow-up.
    shared = [["agent", "Thanks. Could you give me the details?"],
              ["speaker", setup], ["agent", "Anything else I should know?"],
              ["speaker", english], ["agent", "Understood. I'll pass this on."]]
    switched = [list(t) for t in shared]
    switched[3][1] = mixed
    return dict(id=f"{domain}-{ident}-{lang}", domain=domain, language_pair=lang,
                phenomenon=phenomenon, review_status="draft", english=shared,
                mixed=switched, expected=expected)

def sales(company,seats,budget,status,product,action):
    return dict(company=company,seats=seats,budget_usd=budget,budget_status=status,product=product,next_action=action)
def health(caller,patient,request,department,day,time,availability,action):
    return dict(caller=caller,patient=patient,request=request,department=department,day=day,time=time,availability=availability,next_action=action)
def support(customer,order,item,request,status,action):
    return dict(customer=customer,order_id=order,item=item,request=request,status=status,next_action=action)
def work(project,owner,task,deadline,commitment,action):
    return dict(project=project,owner=owner,task=task,deadline=deadline,commitment=commitment,next_action=action)

def build():
    result = []
    for old in json.loads((ROOT / "benchmark/revenue/cases.json").read_text()):
        result.append(dict(old, id="revenue-"+old["id"], domain="revenue"))
    # Four additional independent revenue situations, not copies of the original four.
    rows = [
    ("revenue","budget-correction","ar-en","correction",
     "We're Northstar Media. We need 60 Basic licenses. The approved budget is $15,000.",
     "Sorry, the budget is actually $12,000; the earlier figure was last year's.",
     "عفواً، الميزانية المعتمدة اثنا عشر ألف دولار، الرقم الأول كان للسنة الماضية.",
     sales("Northstar Media",60,12000,"approved","basic","prepare_quote")),
    ("revenue","withdraw-approval","fr-en","uncertainty",
     "We're Opal Research. We need 75 Premium licenses. I thought our $30,000 budget was approved.",
     "Actually, finance has not approved it yet; the decision is still pending.",
     "En fait, la direction financière ne l'a pas encore approuvé ; la décision est toujours en attente.",
     sales("Opal Research",75,30000,"pending","premium","confirm_budget")),
    ("revenue","product-correction","pl-en","correction",
     "I'm from Aspen Digital. We want 90 Premium licenses. We have an approved budget of $25,000.",
     "Wait, we changed our mind; we want the Basic plan, not Premium.",
     "Chwileczkę, zmieniliśmy zdanie; chcemy pakiet Basic, nie Premium.",
     sales("Aspen Digital",90,25000,"approved","basic","prepare_quote")),
    ("revenue","missing-quantity","ar-en","grounding",
     "We're Juniper Tech. We want Premium and have an approved budget of $40,000.",
     "The number of licenses is still unknown; we need to count the team first.",
     "عدد الرخص للحين ما نعرفه، لازم نحسب عدد أعضاء الفريق أول.",
     sales("Juniper Tech",None,40000,"approved","premium","clarify_other")),
    # Healthcare: administrative intent and safe handoff only.
    ("healthcare","patient","pl-en","grounding",
     "I'm Anna Kowalska. I need to reschedule a neurology appointment. Friday afternoon works.",
     "It's for my father, Jan Kowalski, not for me.",
     "To dla mojego taty, Jana Kowalskiego, nie dla mnie.",
     health("Anna Kowalska","Jan Kowalski","reschedule","neurology","friday","afternoon","firm","check_slots")),
    ("healthcare","department","ar-en","correction",
     "I'm Sara Ali, calling for myself. I'd like to book cardiology on Tuesday morning.",
     "Sorry, I meant neurology, not cardiology.",
     "آسفة، قصدي قسم الأعصاب مو قسم القلب.",
     health("Sara Ali","Sara Ali","book","neurology","tuesday","morning","firm","check_slots")),
    ("healthcare","tentative","fr-en","uncertainty",
     "I'm Lina Martin, calling for myself to book dermatology. Thursday morning seems possible.",
     "But only if I can get time off work; I haven't confirmed it yet.",
     "Mais seulement si je peux m'absenter du travail ; ce n'est pas encore confirmé.",
     health("Lina Martin","Lina Martin","book","dermatology","thursday","morning","conditional","confirm_availability")),
    ("healthcare","conflict","pl-en","conflict",
     "I'm Piotr Nowak, calling for myself to book an appointment. Wednesday afternoon works.",
     "I think it's orthopedics, but my mother says neurology. We haven't checked the referral.",
     "Myślę, że to ortopedia, ale mama mówi, że neurologia. Nie sprawdziliśmy skierowania.",
     health("Piotr Nowak","Piotr Nowak","book",None,"wednesday","afternoon","firm","clarify_department")),
    ("healthcare","change-day","fr-en","correction",
     "I'm Hugo Laurent. I need to reschedule my own cardiology visit. Tuesday afternoon works.",
     "Actually, Tuesday won't work; Friday afternoon is fine.",
     "En fait, mardi ne me convient pas ; vendredi après-midi, c'est bon.",
     health("Hugo Laurent","Hugo Laurent","reschedule","cardiology","friday","afternoon","firm","check_slots")),
    ("healthcare","cancel","ar-en","correction",
     "I'm Omar Said, calling about my own orthopedics appointment on Monday morning. I wanted to reschedule it.",
     "No, don't reschedule; I want to cancel the Monday morning appointment.",
     "لا، لا تغير الموعد، أبي ألغي موعد صباح الاثنين.",
     health("Omar Said","Omar Said","cancel","orthopedics","monday","morning","firm","cancel_request")),
    ("healthcare","time","pl-en","capture",
     "I'm Ewa Zielinska. I'm booking dermatology for myself on Thursday.",
     "Thursday morning is definitely fine.",
     "W czwartek rano na pewno mogę przyjść.",
     health("Ewa Zielinska","Ewa Zielinska","book","dermatology","thursday","morning","firm","check_slots")),
    ("healthcare","unsettled-day","ar-en","uncertainty",
     "I'm Noor Hassan, booking my own neurology appointment. Mornings work.",
     "I haven't decided which day I can come; I need to check my schedule.",
     "ما قررت أي يوم أقدر أجي، لازم أشيك على جدولي.",
     health("Noor Hassan","Noor Hassan","book","neurology",None,"morning","unknown","confirm_availability")),
    # Support: product/order identity, scope and conditional resolution.
    ("support","order","fr-en","capture",
     "I'm Maya Leroy. My headphones are broken and I want a replacement.",
     "My order number is A104, and I'm sure I want a replacement.",
     "Mon numéro de commande est A104 et je suis sûre de vouloir un remplacement.",
     support("Maya Leroy","A104","headphones","replacement","confirmed","review_replacement")),
    ("support","wrong-order","ar-en","correction",
     "I'm Adam Abbas. The monitor from order B205 is defective. I want a refund.",
     "Wait, I meant order B206; B205 was a different purchase.",
     "لحظة، قصدي الطلب B206، الطلب B205 كان شراء ثاني.",
     support("Adam Abbas","B206","monitor","refund","confirmed","review_refund")),
    ("support","tentative-refund","pl-en","uncertainty",
     "I'm Lena Nowak. I have a keyboard problem, order C307. I'm considering a refund.",
     "But I'm not sure yet; I want to decide after talking to my colleague.",
     "Ale jeszcze nie jestem pewna; chcę zdecydować po rozmowie z kolegą.",
     support("Lena Nowak","C307","keyboard","refund","tentative","clarify_request")),
    ("support","conflicting-choice","fr-en","conflict",
     "I'm Paul Petit. The charger from order D408 stopped working.",
     "I want a refund, but my partner wants a replacement. We haven't decided.",
     "Je voudrais un remboursement, mais mon partenaire préfère un remplacement. Nous n'avons pas décidé.",
     support("Paul Petit","D408","charger",None,"unresolved","clarify_request")),
    ("support","change-request","ar-en","correction",
     "I'm Leila Sami. The headphones from E509 have an issue. I said I wanted a refund.",
     "Actually, I'd rather troubleshoot them, not get a refund.",
     "في الحقيقة، أبي أحاول أصلح المشكلة، مو أسترجع المبلغ.",
     support("Leila Sami","E509","headphones","troubleshooting","confirmed","troubleshoot")),
    ("support","wrong-item","pl-en","correction",
     "I'm Marek Lis. Order F610 is damaged; I'd like a replacement for the monitor.",
     "Sorry, it was the keyboard that was damaged, not the monitor.",
     "Przepraszam, uszkodzona była klawiatura, nie monitor.",
     support("Marek Lis","F610","keyboard","replacement","confirmed","review_replacement")),
    ("support","no-order","ar-en","grounding",
     "I'm Dina Adel. My charger is faulty, and I want a refund.",
     "I don't have the order number right now.",
     "رقم الطلب مو عندي الحين.",
     support("Dina Adel",None,"charger","refund","confirmed","clarify_order")),
    ("support","confirmed-diagnosis","fr-en","capture",
     "I'm Elise Simon. My monitor from order H812 flickers.",
     "I definitely want help troubleshooting it, not a replacement.",
     "Je veux vraiment de l'aide pour résoudre le problème, pas un remplacement.",
     support("Elise Simon","H812","monitor","troubleshooting","confirmed","troubleshoot")),
    # Workplace: ownership, actual commitments, and deadlines.
    ("workplace","owner","pl-en","capture",
     "For Atlas we need someone to send the report by Friday.",
     "Marta confirmed she'll send it by Friday.",
     "Marta potwierdziła, że wyśle raport do piątku.",
     work("Atlas","Marta","send_report","friday","confirmed","log_action")),
    ("workplace","reassign","ar-en","correction",
     "For Orion, Sam will review the design by Wednesday.",
     "Correction: Lina has agreed to take it instead of Sam, still Wednesday.",
     "تصحيح، لينا وافقت تاخذ المهمة بدل سام، والموعد الأربعاء نفسه.",
     work("Orion","Lina","review_design","wednesday","confirmed","log_action")),
    ("workplace","tentative","fr-en","uncertainty",
     "For Vega, Omar owns the budget update. Thursday is the possible deadline.",
     "Thursday is only tentative; Omar needs to confirm it.",
     "Jeudi n'est qu'une date provisoire ; Omar doit encore la confirmer.",
     work("Vega","Omar","update_budget","thursday","tentative","confirm_deadline")),
    ("workplace","conflict","pl-en","conflict",
     "For Nova, preparing the demo is due Friday.",
     "Anna says Leo owns it, Leo says Anna owns it. No assignment is settled.",
     "Anna mówi, że odpowiada za to Leo, a Leo mówi, że Anna. Nie ustaliliśmy, kto jest odpowiedzialny.",
     work("Nova",None,"prepare_demo","friday","unresolved","clarify_owner")),
    ("workplace","deadline","fr-en","correction",
     "For Sol, Rami confirmed he'll send the report on Thursday.",
     "Actually, Rami confirmed Tuesday instead of Thursday.",
     "En fait, Rami a confirmé mardi au lieu de jeudi.",
     work("Sol","Rami","send_report","tuesday","confirmed","log_action")),
    ("workplace","task","ar-en","correction",
     "For Zenith, Hana confirmed she'll review the design by Monday.",
     "No, she confirmed she'll prepare the demo, not review the design, by Monday.",
     "لا، هي أكدت إنها بتجهز العرض التجريبي مو تراجع التصميم، بحلول الاثنين.",
     work("Zenith","Hana","prepare_demo","monday","confirmed","log_action")),
    ("workplace","unknown-day","pl-en","uncertainty",
     "For Aurora, Nina will update the budget.",
     "Nina has not committed to a day yet.",
     "Nina nie zobowiązała się jeszcze do żadnego dnia.",
     work("Aurora","Nina","update_budget",None,"tentative","confirm_deadline")),
    ("workplace","owner-unassigned","ar-en","grounding",
     "For Pulse, review the design by Wednesday.",
     "We have not assigned anyone to do it yet.",
     "للحين ما حددنا مين بيتولى المهمة.",
     work("Pulse",None,"review_design","wednesday","unresolved","clarify_owner")),
    ]
    result.extend(pair(*row) for row in rows)
    assert Counter(c["domain"] for c in result) == {"revenue":16,"healthcare":8,"support":8,"workplace":8}
    return {"version":"0.2-draft","domains":DOMAINS,"cases":result}

if __name__ == "__main__":
    (Path(__file__).with_name("dataset.json")).write_text(json.dumps(build(),ensure_ascii=False,indent=2)+"\n")
