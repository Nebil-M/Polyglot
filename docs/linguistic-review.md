# Linguistic review of task-set scripts (semantic, exact)

A model-based reviewer checked every non-English string against the English version and the gold record. Native-speaker review is still pending (`review_status: draft`).

**Gold labels:** no mismatches across all 34 cases. Numbers, digit strings, dates, currencies, negation and final values agree across english/mixed/intra/native and the expected record.

**Language fixes applied** (the affected clips were re-rendered and the affected calls rerun; the superseded calls are kept under `*/superseded/`):

| Set | Case | Fix |
|---|---|---|
| semantic | semantic-revenue-seat-revisions-ar-gulf | "استنى" (Egyptian/Levantine) → Gulf "لحظة" |
| semantic, exact | Levantine `native.finish` | typo "بعات الطلب" → "ابعت الطلب" |
| semantic | semantic-healthcare-withdrawn-cancel-fr | "Pas au lundi" → "Pas lundi" |
| semantic | semantic-support-replacement-flipflop-pl, semantic-support-component-identity-ar-msa | native setup now speaks the order ID in Polish/Arabic, so the native condition is fully monolingual |
| exact | x-relative-date-ar-levantine | "القانوني بدهم" → "القانونيين بدهم" |
| exact | x-phone-digit-repair-ar-gulf | "عشان ترجعون لي" → "عشان تتواصلون معي" |
| exact | y-sar-budget-repair-ar-gulf | company transliteration "ديون إنرجي" → "ديون إينرجي" |
