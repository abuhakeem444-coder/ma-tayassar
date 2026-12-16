# يرتّب القراءات النبوية علميًا (قسم ← مسألة ← حديث) ويدمج المكرر. يُشغَّل بعد fix_segs.py ويعدّل data9.json
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.chdir(os.path.dirname(os.path.abspath(__file__)))
from nb_struct import S, MERGED
d = json.load(open('data9.json', encoding='utf-8'))
GR = {"مسلم": "رواه مسلم", "البخاري": "رواه البخاري"}
d['NB'] = [n[:6] + [GR.get(n[6], n[6])] + n[7:] for n in d['NB'] if n[0] not in MERGED]
codes = {n[0] for n in d['NB']}
used = [c for _, ms in S for _, hs, _ in ms for c, _, _ in hs]
assert set(used) == codes and len(used) == len(codes), (codes ^ set(used))
d['NBS'] = [[sec, [[mas, [list(h) for h in hs], g] for mas, hs, g in ms]] for sec, ms in S]
json.dump(d, open('data9.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('NB', len(d['NB']))
