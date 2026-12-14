# يولّد بيانات عرض المصحف (طبعة المدينة 1421هـ، خطوط QPC V2) من مستودع zonetecde/mushaf-layout
# الناتج: mushaf/pNNN.json لكل صفحة، ومفتاح MP (أول آية في كل صفحة) داخل data9.json
import json, os, sys
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(H, '..')
SRC = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/zonetecde/mushaf-layout/mushaf/QPC2'
D = json.load(open(os.path.join(H, 'data9.json'), encoding='utf-8'))
st = [s[2] for s in D['S']]; first = {}
os.makedirs(os.path.join(ROOT, 'mushaf'), exist_ok=True)
for p in range(1, 605):
    d = json.load(open(f'{SRC}/page-{p:03d}.json', encoding='utf-8')); L = []
    for l in d['lines']:
        if l['type'] == 'surah-header': L.append(["h", int(l['surah'])])
        elif l['type'] == 'basmala': L.append(["b", l['qpcV2']])
        else:
            ws = []
            for w in l['words']:
                s, a, _ = map(int, w['location'].split(':')); g = st[s - 1] + a - 1
                ws.append([g, w['qpcV2']]); first.setdefault(g, p)
            L.append(ws)
    open(os.path.join(ROOT, 'mushaf', f'p{p:03d}.json'), 'w', encoding='utf-8').write(json.dumps(L, ensure_ascii=False, separators=(',', ':')))
N = len(D['A']); assert len(first) == N
D['MP'] = [min(a for a in range(N) if first[a] == p) for p in range(1, 605)]
json.dump(D, open(os.path.join(H, 'data9.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('ok', D['MP'][:5])
