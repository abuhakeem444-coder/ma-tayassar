import os
HERE = os.path.dirname(os.path.abspath(__file__))
import bisect
import json
import re
import xml.etree.ElementTree as ET

XML = os.path.join(HERE,"input/quran-data.xml")
TXT = os.path.join(HERE,"input/quran-uthmani.txt")
OUT = os.path.join(HERE,"data8.json")
NXLSX = os.path.join(HERE,"input/nabawi.xlsx")
XLSX = os.path.join(HERE,"input/haramain.xlsx")

root = ET.parse(XML).getroot()
suras = [{"n": int(s.get("index")), "name": s.get("name"), "ayas": int(s.get("ayas")),
          "start": int(s.get("start"))} for s in root.find("suras")]
sst = {s["n"]: s["start"] for s in suras}
def g(s, a): return sst[s] + a - 1

ayat = []
with open(TXT, encoding="utf-8-sig") as f:
    for line in f:
        line = line.rstrip("\r\n")
        if not line.strip() or line.startswith("#"):
            continue
        s, a, t = line.split("|", 2)
        ayat.append((int(s), int(a), t))
N = len(ayat)
assert N == 6236
for i, (s, a, _) in enumerate(ayat):
    assert g(s, a) == i
sura_of = [s for (s, _, _) in ayat]

# الصفحات والأوزان
page_starts = [g(int(p.get("sura")), int(p.get("aya"))) for p in root.find("pages")]
assert len(page_starts) == 604
page_of = [bisect.bisect_right(page_starts, i) for i in range(N)]
def letters(t): return len(re.sub(r"[ً-ٰٟۖ-ۭ\s]", "", t))
ch = [letters(t) for (_, _, t) in ayat]
ptot = {}
for i in range(N): ptot[page_of[i]] = ptot.get(page_of[i], 0) + ch[i]
P = [0.0]
for i in range(N): P.append(P[-1] + ch[i] / ptot[page_of[i]])
def L(a, b): return P[b] - P[a]  # نصف مفتوح [a,b)

juz_starts = [g(int(j.get("sura")), int(j.get("aya"))) for j in root.find("juzs")]
def juz_of(i): return bisect.bisect_right(juz_starts, i)

# مواضع القطع المسموحة: بدايات السور والأرباع والركوعات
breaks = set(sst.values())
for q in root.find("hizbs"): breaks.add(g(int(q.get("sura")), int(q.get("aya"))))
for r in root.find("rukus"): breaks.add(g(int(r.get("sura")), int(r.get("aya"))))
breaks = sorted(b for b in breaks if b >= sst[2])  # الفاتحة تُقرأ في كل ركعة فتُستثنى
BL = breaks + [N]

def same_sura(a, b): return sura_of[a] == sura_of[b - 1]

# الحدود للصلاة كاملة (مستقاة من قراءات الحرمين): قصير < 1، متوسط 1–1.75، طويل 1.75–3
TOT = {"s": (0.3, 1.0), "m": (1.0, 1.75), "l": (1.75, 3.1)}
def cls_of(t): return "s" if t < 1 else ("m" if t < 1.75 else "l")
CLASSES = {  # حدود الركعة الواحدة وهدفها
    "s": (0.15, 0.5, 0.35),
    "m": (0.5, 0.875, 0.7),
    "l": (0.875, 1.55, 1.05),
}
MIN_RATIO = 0.7

cards = []
def add(kind, cls, a1, b1, a2, b2):
    cards.append({"k": kind, "c": cls, "r": [[a1, b1 - 1], [a2, b2 - 1]],
                  "p": [round(L(a1, b1), 2), round(L(a2, b2), 2)],
                  "j": juz_of(a1), "pg": [page_of[a1], page_of[b2 - 1]], "s": sura_of[a1]})

for cls, (lo, hi, tgt) in CLASSES.items():
    i = 0
    while i < len(breaks):
        s = BL[i]
        best = None
        for mi in range(i + 1, len(BL)):
            m = BL[mi]
            l1 = L(s, m)
            if l1 > hi or not same_sura(s, m):
                break
            if l1 < lo:
                continue
            for ei in range(mi + 1, len(BL)):
                e = BL[ei]
                l2 = L(m, e)
                if l2 > hi or not same_sura(m, e):
                    break
                if l2 < lo:
                    continue
                if not (TOT[cls][0] <= l1 + l2 < TOT[cls][1]):
                    continue
                ratio = min(l1, l2) / max(l1, l2)
                if ratio < MIN_RATIO:
                    continue
                score = (1 - ratio) + abs((l1 + l2) / 2 - tgt) / tgt * 0.5
                if best is None or score < best[0]:
                    best = (score, m, e, ei)
        if best:
            _, m, e, ei = best
            add("seg", cls, s, m, m, e)
            i = ei
        else:
            i += 1

# أزواج السور الكاملة في المفصل (من ق)
def slen(n): return L(sst[n], sst[n] + suras[n - 1]["ayas"])
for n in range(50, 114):
    l1, l2 = slen(n), slen(n + 1)
    if l1 + l2 > 3.1 or min(l1, l2) / max(l1, l2) < 0.5:
        continue
    cls = cls_of(l1 + l2)
    a1 = sst[n]; b1 = a1 + suras[n - 1]["ayas"]
    a2 = sst[n + 1]; b2 = a2 + suras[n]["ayas"]
    add("sura", cls, a1, b1, a2, b2)

# تحقق: كل ركعة داخل سورة واحدة وتبدأ عند موضع قطع
bset = set(breaks)
for c in cards:
    for (a, b) in c["r"]:
        assert sura_of[a] == sura_of[b], c
        assert a in bset, c
        assert b + 1 == N or (b + 1) in bset, c

from collections import Counter
print("عدد البطاقات:", len(cards))
print("حسب الفئة:", Counter(c["c"] for c in cards))
print("حسب النوع:", Counter(c["k"] for c in cards))
print("في المفصل (من ق):", Counter(c["c"] for c in cards if c["s"] >= 50))
print("خارج المفصل:", Counter(c["c"] for c in cards if c["s"] < 50))
print("أجزاء بلا بطاقات:", [j for j in range(1, 31) if not any(c["j"] == j for c in cards)])

# ---------- اختيارات الحرمين ----------
import openpyxl
def nrm(x): return re.sub(r"[ً-ٰٟ]", "", str(x)).replace("إ", "ا").replace("أ", "ا").strip()
SNAME = {nrm(s["name"]): s["n"] for s in suras}
PRAYERS = ["الفجر", "المغرب", "العشاء", "الجمعة"]
wb = openpyxl.load_workbook(XLSX, data_only=True)
har = {}
for pi, pname in enumerate(PRAYERS + ["غير محدد"]):
    for row in wb[pname].iter_rows(min_row=2, values_only=True):
        if not row or not row[0]:
            continue
        sname, x, y = row[:3]
        n = SNAME[nrm(sname)]
        assert isinstance(x, int) and isinstance(y, int) and 1 <= x <= y <= suras[n - 1]["ayas"], row
        key = (g(n, x), g(n, y))
        har.setdefault(key, 0)
        if pi < 4:
            har[key] |= 1 << pi
# تحقق: ورقة الكل = اتحاد الأوراق
kul = set()
for row in wb["الكل"].iter_rows(min_row=2, values_only=True):
    if row and row[0]:
        n = SNAME[nrm(row[0])]; kul.add((g(n, row[1]), g(n, row[2])))
assert kul == set(har), "ورقة الكل لا تطابق مجموع الأوراق"
# أسماء الأئمة
IMX = os.path.join(HERE,"input/imams.xlsx")
imam_of = {}
for row in openpyxl.load_workbook(IMX, data_only=True).active.iter_rows(min_row=2, values_only=True):
    if not row or not row[1]:
        continue
    im, sname, x, y = row[:4]
    n = SNAME[nrm(sname)]
    assert 1 <= x <= y <= suras[n - 1]["ayas"]
    key = (g(n, x), g(n, y))
    lst = []
    for part in re.split(r"[،,]", str(im)):
        part = part.strip()
        if not part:
            continue
        mm = re.search(r"\((\d+)\)\s*$", part)
        lst.append((re.sub(r"\s*\(\d+\)\s*$", "", part).strip(), int(mm.group(1)) if mm else 1))
    imam_of[key] = lst
    har.setdefault(key, 0)  # مقاطع جديدة بلا فرض معروف
imcount = Counter(p for v in imam_of.values() for p, _ in v)
IMAMS = [k for k, _ in imcount.most_common()]
IMI = {k: i for i, k in enumerate(IMAMS)}
print("الأئمة:", len(IMAMS), "مقاطع بلا إمام:", sum(1 for k in har if k not in imam_of), "بلا فرض:", sum(1 for v in har.values() if v == 0))

def _n(t):
    t = re.sub(r"[\u064B-\u065F\u0670\u06D6-\u06ED\u0640]", "", t)
    return re.sub("[ٱأإآ]", "ا", t)
OPENERS = re.compile(r"^(يايها|الم تر|واذ |واذكر|ولقد|هل اتىك|واتل عليهم|واضرب لهم|ومن ءايته)")
opener = {i for i in range(N) if OPENERS.match(_n(ayat[i][2]))}
meaning = bset | opener          # مواضع ابتداء معنى: ركوع، ربع حزب، فاتحة موضوع
LO, HI, TGT = 0.52, 0.68, 0.60   # الركعة الأولى أطول

def split(a, b):
    """يرجع (أول آية في الركعة الثانية، نوع التقسيم)
       1: موضع معنى والأولى أطول، 2: موضع معنى فقط، 3: بالمقدار والأولى أطول، 0: حسب اختيار الإمام"""
    if b - a + 1 <= 3:
        return -1, 0
    tot = L(a, b + 1)
    share = lambda m: L(a, m) / tot
    cands = range(a + 2, b)  # لا تقل الركعة عن آيتين
    if not cands:
        return -1, 0
    pick = lambda xs: min(xs, key=lambda m: abs(share(m) - TGT))
    for pool in (bset, opener):
        xs = [m for m in cands if m in pool and LO <= share(m) <= HI]
        if xs:
            return pick(xs), 1
    xs = [m for m in cands if m in meaning and 0.38 <= share(m) <= 0.78]
    if xs:
        return pick(xs), 2
    xs = [m for m in cands if 0.5 < share(m) <= 0.75]
    if xs:
        return pick(xs), 3
    return -1, 0

H = []
for (a, b), mask in sorted(har.items()):
    m, k = -1, 0  # بيانات الحرمين لا تحدد الركعات، فلا نقسمها من عندنا
    t = L(a, b + 1)
    H.append([a, b, m, mask, round(t, 2), round(L(a, m), 2) if m > 0 else 0, k, [[IMI[p], c] for p, c in imam_of.get((a, b), [])]])
print("الحرمين:", len(H), Counter(cls_of(h[4]) for h in H))
for pi, pn in enumerate(PRAYERS):
    print("  ", pn, Counter(cls_of(h[4]) for h in H if h[3] >> pi & 1))
print("  أنواع التقسيم (0 إمام،1 معنى+أطول،2 معنى،3 مقدار):", sorted(Counter(h[6] for h in H).items()))
sh = sorted(h[5] / h[4] for h in H if h[2] > 0)
print("  نسبة الأولى: الوسيط", round(sh[len(sh) // 2], 2), "p10", round(sh[len(sh) // 10], 2), "p90", round(sh[9 * len(sh) // 10], 2))
# إعادة تقسيم المقاطع الآلية بالقاعدة نفسها (أزواج السور تبقى عند حد السورة)
for c in cards:
    (a1, b1), (a2, b2) = c["r"]
    if c["k"] == "sura":
        c["sk"] = 1 if L(a1, b1 + 1) >= L(a2, b2 + 1) else 2
        continue
    m, k = split(a1, b2)
    if m < 0:
        c["sk"] = 2; continue  # يبقى تقسيمه الأصلي عند رأس ربع أو ركوع
    c["r"] = [[a1, m - 1], [m, b2]]
    c["p"] = [round(L(a1, m), 2), round(L(m, b2 + 1), 2)]
    c["sk"] = k
print("المقاطع الآلية:", sorted(Counter(c["sk"] for c in cards).items()))

# ---------- القراءات النبوية (تُنقل كما هي) ----------
def nrm2(x): return nrm(x).replace("آ", "ا")
SN2 = {nrm2(su["name"]): su["n"] for su in suras}
NB = []
NBT = json.load(open(os.path.join(HERE,"input/nb_texts.json"), encoding="utf-8"))
for row in openpyxl.load_workbook(NXLSX, data_only=True).active.iter_rows(min_row=2, values_only=True):
    if not any(row):
        continue
    code, prayer, text, typ, snames, x, y, rak, amt, grade, dal, src, notes, rank = row[:14]
    reads = []
    names = [t.strip() for t in (snames or "").split("؛") if t.strip()]
    for nmx in names:
        n = SN2.get(nrm2(nmx))
        if not n:
            continue  # اسم غير محدد مثل «حم»
        if len(names) == 1 and isinstance(x, int) and isinstance(y, int):
            assert 1 <= x <= y <= suras[n - 1]["ayas"], row
            reads.append([g(n, x), g(n, y), round(L(g(n, x), g(n, y) + 1), 2)])
        else:
            reads.append([g(n, 1), g(n, suras[n - 1]["ayas"]), round(L(g(n, 1), g(n, suras[n - 1]["ayas"]) + 1), 2)])
    tier = 0 if rank and rank <= 7 else (1 if rank == 8 else 2)
    clean = lambda v: "" if v is None else str(v).strip()
    if tier == 2:
        continue  # حذف الضعيف وما لا يثبت
    full = NBT[clean(code)]
    NB.append([clean(code), clean(prayer), clean(text), clean(typ), clean(rak), clean(amt),
               clean(grade), clean(dal), clean(src), clean(notes), rank or 99, tier, reads, full[0], full[1]])
print("القراءات النبوية:", len(NB), Counter(n[11] for n in NB))

# ---------- المناسبات (مسودة غير مراجعة) ----------
CATS = ["افتتاح المجالس", "المطر والظواهر الكونية", "رمضان والصيام", "الحج والعمرة",
        "التقوى والإيمان", "العلم والتعلم", "الصبر والابتلاء", "التوبة والاستغفار",
        "الزواج والأسرة", "الأخلاق والآداب", "الموت والآخرة", "الرجاء والرحمة"]
OCC = [
    ("حق التقوى", [0, 4], 3, 102, 102),
    ("القول السديد", [0, 4], 33, 70, 71),
    ("خلقكم من نفس واحدة", [0, 8], 4, 1, 1),
    ("ولتنظر نفس ما قدمت لغد", [0, 4, 10], 59, 18, 19),
    ("ينزل الغيث", [1], 42, 28, 28),
    ("استغفروا ربكم يرسل السماء", [1, 7], 71, 10, 12),
    ("البرق والرعد", [1], 13, 12, 13),
    ("يزجي سحاباً", [1], 24, 43, 43),
    ("الرياح والسحاب", [1], 30, 48, 50),
    ("كتب عليكم الصيام", [2], 2, 183, 185),
    ("وإذا سألك عبادي عني", [2, 11], 2, 186, 186),
    ("ليلة القدر", [2], 97, 1, 5),
    ("أول بيت وضع للناس", [3], 3, 96, 97),
    ("وأذن في الناس بالحج", [3], 22, 26, 29),
    ("الحج أشهر معلومات", [3], 2, 196, 197),
    ("هدى للمتقين", [4], 2, 2, 5),
    ("صفات المؤمنين", [4], 8, 2, 4),
    ("قد أفلح المؤمنون", [4], 23, 1, 11),
    ("اقرأ", [5], 96, 1, 5),
    ("يرفع الله الذين أوتوا العلم", [5], 58, 11, 11),
    ("هل يستوي الذين يعلمون", [5], 39, 9, 9),
    ("وقل رب زدني علماً", [5], 20, 114, 114),
    ("وبشر الصابرين", [6, 10], 2, 153, 157),
    ("أجر الصابرين", [6], 39, 10, 10),
    ("اصبروا وصابروا", [6], 3, 200, 200),
    ("لا تقنطوا من رحمة الله", [7, 11], 39, 53, 55),
    ("وسارعوا إلى مغفرة", [7], 3, 133, 136),
    ("توبة نصوحاً", [7], 66, 8, 8),
    ("مودة ورحمة", [8], 30, 21, 21),
    ("قرة أعين", [8], 25, 74, 74),
    ("وبالوالدين إحساناً", [8, 9], 17, 23, 24),
    ("وصايا لقمان", [9, 8], 31, 13, 19),
    ("لا يسخر قوم من قوم", [9], 49, 11, 13),
    ("عباد الرحمن", [9], 25, 63, 67),
    ("العدل والإحسان", [9], 16, 90, 90),
    ("كل نفس ذائقة الموت", [10], 3, 185, 185),
    ("كل من عليها فان", [10], 55, 26, 27),
    ("سكرة الموت", [10], 50, 19, 22),
    ("إذا بلغت الحلقوم", [10], 56, 83, 96),
    ("النفس المطمئنة", [10, 11], 89, 27, 30),
    ("رحمتي وسعت كل شيء", [11], 7, 156, 156),
    ("الغفور الرحيم", [11], 15, 49, 50),
]
occ = []
for idx, (title, cats, s, a1, a2) in enumerate(OCC):
    assert 1 <= a1 <= a2 <= suras[s - 1]["ayas"], (title, s, a1, a2)
    a, b = g(s, a1), g(s, a2)
    occ.append({"id": f"o{idx}", "t": title, "cat": cats, "r": [a, b],
                "p": round(L(a, b + 1), 2), "j": juz_of(a), "pg": [page_of[a], page_of[b]]})

# طباعة أول كلمات كل مرجع للتحقق اليدوي
for o in occ:
    a, b = o["r"]
    s, x, t = ayat[a]
    print(f'{o["t"]:<28} {suras[s-1]["name"]} {x}-{ayat[b][1]} :: {" ".join(t.split()[:5])}')

# فصل البسملة الملصقة بأول آية (عدا الفاتحة والتوبة) لتُعرض سطراً مستقلاً
texts = [t for (_, _, t) in ayat]
for s in suras:
    if s["n"] in (1, 9):
        continue
    w = texts[s["start"]].split(" ")
    assert re.sub(r"[^ء-ي]", "", w[0]) == "بسم" and len(w) > 4, s["n"]
    texts[s["start"]] = " ".join(w[4:])
data = {
    "A": texts,
    "S": [[s["name"], s["ayas"], s["start"]] for s in suras],
    "JZ": juz_starts,
    "PG": page_starts,
    "C": [[c["k"] == "sura" and 1 or 0, "sml".index(c["c"]), c["r"][0][0], c["r"][0][1],
           c["r"][1][0], c["r"][1][1], c["p"][0], c["p"][1], c["sk"]] for c in cards],
    "H": H,
    "IM": IMAMS,
    "NB": NB,
    "CAT": CATS,
    "O": [[o["t"], o["cat"], o["r"][0], o["r"][1], o["p"]] for o in occ],
}
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
print("حجم البيانات KB:", len(json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode()) // 1024)
