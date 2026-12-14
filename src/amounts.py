# يوحّد المقادير على أسطر مصحف المدينة 1421هـ: الوجه = 15 سطرًا
# وزن الآية = مجموع (1 ÷ عدد كلمات السطر) لكل كلمة منها، ثم يُقسم على 15
# يعدّل data9.json: مقادير المقاطع المقترحة (C) والحرمين (H) والقراءات النبوية، ويجعل أرقام الصفحات PG على الطبعة نفسها
import json, os
H_ = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(H_, '..')
D = json.load(open(os.path.join(H_, 'data9.json'), encoding='utf-8'))
N = len(D['A']); w = [0.0] * N
for p in range(1, 605):
    for l in json.load(open(os.path.join(ROOT, 'mushaf', f'p{p:03d}.json'), encoding='utf-8')):
        if isinstance(l[0], list):
            for a, _ in l: w[a] += 1 / len(l)
P = [0.0]
for x in w: P.append(P[-1] + x / 15)
L = lambda a, b: round(P[b + 1] - P[a], 2)   # من a إلى b شاملًا
cls = lambda t: 0 if t < 1 else (1 if t < 1.75 else 2)
for c in D['C']:
    c[6], c[7] = L(c[2], c[3]), L(c[4], c[5]); c[1] = cls(c[6] + c[7])
for h in D['H']:
    a, b, m = h[0], h[1], h[2]
    h[4] = L(a, b); h[5] = L(a, m - 1) if m > 0 else 0
for n in D['NB']:
    for r in n[12]: r[2] = L(r[0], r[1])
D['PG'] = D['MP']
json.dump(D, open(os.path.join(H_, 'data9.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
from collections import Counter
print('C', Counter(c[1] for c in D['C']), 'H', Counter(cls(h[4]) for h in D['H']))
