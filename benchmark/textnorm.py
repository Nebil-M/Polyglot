"""Multilingual (en/fr/pl/ar) transcript normalization for WER/CER.

Pipeline: lowercase; strip Arabic diacritics/tatweel; normalize Arabic letter
variants (alef forms, ta marbuta, alef maqsura, Persian ya/kaf); Arabic-Indic
digits -> ASCII; strip punctuation; split script/digit boundaries; merge
spelled single Latin letters ("g r" -> "gr"); then a small rule-based inverse
text normalization (ITN) turns number words in all four languages into digit
strings, and every digit string is split into one token per digit.

Per-digit tokens make WER invariant to how a transcriber groups numbers
("zero five five three" vs "0553" vs "05 53") while still charging one
error per wrong digit. ITN is applied identically to reference and hypothesis.
"""
import re
import unicodedata

AR_DIACRITICS = re.compile(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u0640]")
AR_MAP = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ة": "ه", "ى": "ي",
                        "ی": "ي", "ي": "ي", "ک": "ك", "ګ": "ك",
                        "٠": "0", "١": "1", "٢": "2", "٣": "3", "٤": "4", "٥": "5",
                        "٦": "6", "٧": "7", "٨": "8", "٩": "9",
                        "۰": "0", "۱": "1", "۲": "2", "۳": "3", "۴": "4", "۵": "5",
                        "۶": "6", "۷": "7", "۸": "8", "۹": "9"})


def base_norm(text):
    s = unicodedata.normalize("NFC", text or "").lower()
    s = AR_DIACRITICS.sub("", s).translate(AR_MAP)
    s = s.replace("\u200c", "").replace("\u200f", "").replace("\u200e", "")
    return s


# ---- number lexicon (keys are base_norm()-ed) -------------------------------
# kinds: U unit 0-9, T 10-19, X tens, M "hundred" (multiplier or standalone),
# H standalone hundreds (pl/ar compounds), K scale.
_LEX = {}


def _add(kind, value, *words):
    for w in words:
        _LEX[base_norm(w)] = (kind, value)


# English
for v, w in enumerate("zero one two three four five six seven eight nine".split()):
    _add("U", v, w)
for v, w in enumerate("ten eleven twelve thirteen fourteen fifteen sixteen seventeen "
                      "eighteen nineteen".split(), 10):
    _add("T", v, w)
for v, w in zip(range(20, 100, 10), "twenty thirty forty fifty sixty seventy eighty ninety".split()):
    _add("X", v, w)
_add("M", 100, "hundred"); _add("K", 1000, "thousand"); _add("K", 10**6, "million")
for v, w in enumerate("_ first second third fourth fifth sixth seventh eighth ninth".split()):
    if v: _add("U", v, w)
for v, w in enumerate("tenth eleventh twelfth thirteenth fourteenth fifteenth sixteenth "
                      "seventeenth eighteenth nineteenth".split(), 10):
    _add("T", v, w)
for v, w in zip(range(20, 100, 10), "twentieth thirtieth fortieth fiftieth sixtieth "
                                    "seventieth eightieth ninetieth".split()):
    _add("X", v, w)
# French
for v, w in enumerate("zéro un deux trois quatre cinq six sept huit neuf".split()):
    _add("U", v, w)
_add("U", 1, "une", "premier", "première")
for v, w in enumerate("dix onze douze treize quatorze quinze seize".split(), 10):
    _add("T", v, w)
for v, w in zip(range(20, 100, 10), "vingt trente quarante cinquante soixante septante "
                                    "quatrevingt nonante".split()):
    _add("X", v, w)
_add("X", 20, "vingts"); _add("X", 80, "huitante")
_add("M", 100, "cent", "cents"); _add("K", 1000, "mille"); _add("K", 10**6, "millions")
_add("T", 10, "dixième"); _add("U", 2, "deuxième"); _add("U", 3, "troisième")
# Polish (incl. common case forms)
_add("U", 0, "zero")
_add("U", 1, "jeden", "jedna", "jedno", "jednego", "pierwszy", "pierwszego")
_add("U", 2, "dwa", "dwie", "dwóch", "dwu", "drugi", "drugiego")
_add("U", 3, "trzy", "trzech", "trzeci", "trzeciego")
_add("U", 4, "cztery", "czterech", "czwartego")
_add("U", 5, "pięć", "pięciu", "piątego")
_add("U", 6, "sześć", "sześciu", "szóstego")
_add("U", 7, "siedem", "siedmiu", "siódmego")
_add("U", 8, "osiem", "ośmiu", "ósmego")
_add("U", 9, "dziewięć", "dziewięciu", "dziewiątego")
_add("T", 10, "dziesięć", "dziesięciu", "dziesiątego")
for v, ws in enumerate([("jedenaście", "jedenastu", "jedenastego"), ("dwanaście", "dwunastu", "dwunastego"),
                        ("trzynaście", "trzynastu", "trzynastego"), ("czternaście", "czternastu", "czternastego"),
                        ("piętnaście", "piętnastu", "piętnastego"), ("szesnaście", "szesnastu", "szesnastego"),
                        ("siedemnaście", "siedemnastu", "siedemnastego"),
                        ("osiemnaście", "osiemnastu", "osiemnastego"),
                        ("dziewiętnaście", "dziewiętnastu", "dziewiętnastego")], 11):
    _add("T", v, *ws)
for v, ws in zip(range(20, 100, 10), [
        ("dwadzieścia", "dwudziestu", "dwudziestego"), ("trzydzieści", "trzydziestu", "trzydziestego"),
        ("czterdzieści", "czterdziestu"), ("pięćdziesiąt", "pięćdziesięciu"),
        ("sześćdziesiąt", "sześćdziesięciu"), ("siedemdziesiąt", "siedemdziesięciu"),
        ("osiemdziesiąt", "osiemdziesięciu"), ("dziewięćdziesiąt", "dziewięćdziesięciu")]):
    _add("X", v, *ws)
for v, ws in zip(range(100, 1000, 100), [
        ("sto", "stu"), ("dwieście", "dwustu"), ("trzysta", "trzystu"), ("czterysta", "czterystu"),
        ("pięćset", "pięciuset"), ("sześćset", "sześciuset"), ("siedemset", "siedmiuset"),
        ("osiemset", "ośmiuset"), ("dziewięćset", "dziewięciuset")]):
    _add("H", v, *ws)
_add("K", 1000, "tysiąc", "tysiące", "tysięcy", "tysiąca")
# Arabic (MSA + Gulf/Egyptian/Levantine spellings)
_add("U", 0, "صفر")
_add("U", 1, "واحد", "واحده", "اول", "الاول")
_add("U", 2, "اثنين", "اتنين", "اثنان", "اثنتين", "تنين", "ثاني", "الثاني")
_add("U", 3, "ثلاثه", "تلاته", "ثلاث", "تلات", "ثالث", "تالت")
_add("U", 4, "اربعه", "اربع", "رابع")
_add("U", 5, "خمسه", "خمس", "خامس")
_add("U", 6, "سته", "ست", "سادس")
_add("U", 7, "سبعه", "سبع", "سابع")
_add("U", 8, "ثمانيه", "تمانيه", "ثماني", "ثمان", "تمن", "ثامن", "تامن")
_add("U", 9, "تسعه", "تسع", "تاسع")
_add("T", 10, "عشره", "عشر", "عاشر")
_add("T", 11, "احدعشر", "احداشر", "حداشر", "احدى عشر")
_add("T", 12, "اتناشر", "اثناشر", "اثنعشر")
_add("T", 13, "تلتاشر", "ثلاثطعش", "ثلطاشر")
_add("T", 14, "اربعتاشر", "اربعطعش")
_add("T", 15, "خمستاشر", "خمسطاشر", "خمسطعش")
_add("T", 16, "ستاشر", "سطاشر")
_add("T", 17, "سبعتاشر", "سبعطاشر")
_add("T", 18, "تمنتاشر", "ثمنتاشر", "تمنطاشر")
_add("T", 19, "تسعتاشر", "تسعطاشر")
for v, ws in zip(range(20, 100, 10), [("عشرين", "عشرون"), ("ثلاثين", "تلاتين", "ثلاثون"),
                                      ("اربعين", "اربعون"), ("خمسين", "خمسون"), ("ستين", "ستون"),
                                      ("سبعين", "سبعون"), ("ثمانين", "تمانين", "ثمانون"),
                                      ("تسعين", "تسعون")]):
    _add("X", v, *ws)
_add("M", 100, "ميه", "مايه", "مائه", "مئه", "مية")
_add("H", 200, "ميتين", "متين", "مائتين", "مئتين", "مائتان")
_add("H", 300, "تلتميه", "ثلاثمائه", "ثلاثميه"); _add("H", 400, "اربعميه", "اربعمائه")
_add("H", 500, "خمسميه", "خمسمائه"); _add("H", 600, "ستميه", "ستمائه")
_add("H", 700, "سبعميه", "سبعمائه"); _add("H", 800, "تمنميه", "ثمانمائه")
_add("H", 900, "تسعميه", "تسعمائه")
_add("K", 1000, "الف", "الاف", "لاف")

AR_PREFIXES = ("وال", "بال", "ال", "و", "ب")
CONNECTORS = {"and", "et", "و"}
BOUNDARY = "\x00"
PERCENT = [("pour cent", "percent"), ("per cent", "percent"), ("procent", "percent"),
           ("في الميه", "percent"), ("في المئه", "percent"), ("في المائه", "percent"),
           ("بالميه", "percent"), ("بالمئه", "percent"), ("بالمائه", "percent")]


def lookup(tok):
    """-> (kind, value, word, had_wa) or None."""
    if tok in _LEX:
        return (*_LEX[tok], tok, False)
    for p in AR_PREFIXES:
        if tok.startswith(p) and tok[len(p):] in _LEX and len(tok) > len(p)+1:
            return (*_LEX[tok[len(p):]], tok[len(p):], p.startswith("و"))
    return None


class _Num:
    def __init__(self):
        self.total = 0; self.cur = 0; self.last = None; self.lastword = None; self.lastval = None

    def started(self):
        return self.last is not None

    def can(self, kind, value, word, wa):
        last = self.last
        if last is None: return True
        if kind == "U":
            if last == "X" and self.cur % 10 == 0: return True
            if last in ("M", "H", "K"): return True
            if last == "T" and self.lastword == "dix": return True
            return False
        if kind == "T":
            if last in ("M", "H", "K"): return True
            if last == "X" and self.cur % 100 in (60, 80) and self.lastword in ("soixante", "vingt", "quatrevingt"):
                return True
            if word == "عشر" and last == "U" and self.cur % 10 == self.lastval: return True
            return False
        if kind == "X":
            if last in ("M", "H", "K"): return True
            if last == "U" and wa and self.cur % 100 < 10: return True        # ar "khamsa w thamanin"
            if word in ("vingt", "vingts") and last == "U" and self.lastval == 4: return True  # quatre-vingt
            return False
        if kind == "M":
            return last == "U" or last == "K"
        if kind == "H":
            return last == "K"
        if kind == "K":
            return last in ("U", "T", "X", "M", "H") and (self.cur > 0 or self.total == 0)
        return False

    def add(self, kind, value, word):
        if kind == "X" and word in ("vingt", "vingts") and self.last == "U" and self.lastval == 4:
            self.cur += 76
        elif kind == "T" and word == "عشر" and self.last == "U":
            self.cur += 10
        elif kind == "M":
            if self.last == "U":
                self.cur = self.cur - self.lastval + self.lastval*100
            else:
                self.cur += 100
        elif kind == "K":
            if self.last is None: self.cur = 1
            self.total += self.cur*value; self.cur = 0
        else:
            self.cur += value
        self.last, self.lastword, self.lastval = kind, word, value

    def value(self):
        return str(self.total+self.cur)


def itn(tokens):
    """Replace number-word runs by digit strings; returns list of (token, is_number)."""
    out, num = [], _Num()

    def flush():
        nonlocal num
        if num.started(): out.append((num.value(), True))
        num = _Num()

    i = 0
    while i < len(tokens):
        t = tokens[i]
        if t.isdigit():
            flush(); out.append((t, True)); i += 1; continue
        if t == "oh" and (num.started() or (out and out[-1][1])):
            flush(); out.append(("0", True)); i += 1; continue
        hit = lookup(t)
        if hit:
            kind, value, word, wa = hit
            if not num.can(kind, value, word, wa):
                flush()
            num.add(kind, value, word); i += 1; continue
        if t == BOUNDARY:
            flush(); i += 1; continue
        if t in CONNECTORS and num.started() and i+1 < len(tokens):
            nxt = lookup(tokens[i+1])
            ok = nxt and ((t == "and" and num.last in ("M", "H", "K")) or
                          (t == "et" and num.last == "X" and nxt[2] in ("un", "une", "onze")) or
                          t == "و")
            if ok and num.can(nxt[0], nxt[1], nxt[2], t == "و" or nxt[3]):
                kind, value, word, _ = nxt
                num.add(kind, value, word); i += 2; continue
        flush(); out.append((t, False)); i += 1
    flush()
    return out


def _pre(text):
    s = base_norm(text)
    cur = {"$": "dollars", "€": "euros", "£": "pounds"}
    s = re.sub(r"([$€£])\s*(\d[\d.,\s]*\d|\d)", lambda m: f" {m[2]} {cur[m[1]]} ", s)
    s = re.sub(r"[$€£]", lambda m: f" {cur[m[0]]} ", s)
    s = re.sub(r"(?<=\d)[,.](?=\d{3}(?!\d))", "", s)        # 18,000 / 18.000 -> 18000
    s = re.sub(r"(\d+)(?:st|nd|rd|th|ème|eme|er|re|e|go|ego)\b", r"\1", s)
    s = s.replace("%", " percent ")
    for a, b in PERCENT:
        s = s.replace(a, b)
    s = re.sub(r"[’'`]", "", s)
    s = re.sub(r"[,.;:!?،؛؟…]", " \x00 ", s)  # clause punctuation ends a number
    s = "".join(" " if unicodedata.category(ch)[0] in "PS" else ch for ch in s)
    # split digit/letter and Latin/Arabic boundaries
    s = re.sub(r"(?<=\d)(?=[^\d\s])|(?<=[^\d\s])(?=\d)", " ", s)
    s = re.sub(r"(?<=[a-zà-ÿąćęłńóśźż])(?=[\u0600-\u06FF])|(?<=[\u0600-\u06FF])(?=[a-zà-ÿąćęłńóśźż])", " ", s)
    return s


def _merge_letters(toks):
    out, run = [], []
    for t in toks + [None]:
        if t == BOUNDARY:
            if len(run) >= 2: out.append("".join(run))
            else: out.extend(run)
            run = []; out.append(t); continue
        if t is not None and len(t) == 1 and "a" <= t <= "z":
            run.append(t); continue
        if len(run) >= 2: out.append("".join(run))
        else: out.extend(run)
        run = []
        if t is not None: out.append(t)
    return out


def analyze(text):
    """-> dict(tokens=[per-digit tokens], numbers=[digit strings], stream=all digits,
    raw_tokens=[tokens without ITN])."""
    toks = _merge_letters(_pre(text).split())
    pairs = itn(toks)
    toks = [t for t in toks if t != BOUNDARY]
    tokens, numbers = [], []
    for t, isnum in pairs:
        if isnum:
            numbers.append(t); tokens.extend(list(t))
        else:
            tokens.append(t)
    return {"tokens": tokens, "numbers": numbers, "stream": "".join(numbers),
            "raw_tokens": toks, "text": " ".join(tokens)}


def edit_counts(ref, hyp):
    """Levenshtein alignment counts (S, D, I) between token sequences."""
    n, m = len(ref), len(hyp)
    prev = [(j, 0, 0, j) for j in range(m+1)]  # (cost, S, D, I)
    for i in range(1, n+1):
        cur = [(i, 0, i, 0)]
        for j in range(1, m+1):
            if ref[i-1] == hyp[j-1]:
                best = prev[j-1]
            else:
                c_s, c_d, c_i = prev[j-1], prev[j], cur[j-1]
                best = min((c_s[0]+1, c_s[1]+1, c_s[2], c_s[3]),
                           (c_d[0]+1, c_d[1], c_d[2]+1, c_d[3]),
                           (c_i[0]+1, c_i[1], c_i[2], c_i[3]+1))
            cur.append(best)
        prev = cur
    _, s, d, ins = prev[m]
    return s, d, ins


def error_rate(ref, hyp):
    if not ref: return 0.0 if not hyp else 1.0
    s, d, i = edit_counts(ref, hyp)
    return (s+d+i)/len(ref)
