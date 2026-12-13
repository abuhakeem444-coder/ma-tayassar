# يبني index.html من القالب والبيانات وصور الثلث
import json, os
H = os.path.dirname(os.path.abspath(__file__))
s = open(os.path.join(H, 'template_s_tl.html'), encoding='utf-8').read()
tl = json.load(open(os.path.join(H, 'thuluth.json')))
css = "\n".join(f'.tl-{k} {{ --ar: {v["w"]} / {v["h"]}; --m: url(data:image/png;base64,{v["d"]}); }}' for k, v in tl.items())
s = s.replace('/*__TL_CSS__*/', css).replace('__DATA_JSON__', open(os.path.join(H, 'data9.json'), encoding='utf-8').read())
open(os.path.join(H, '..', 'index.html'), 'w', encoding='utf-8').write(s)
print('KB', len(s.encode()) // 1024)
