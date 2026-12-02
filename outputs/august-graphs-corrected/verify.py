from pathlib import Path
import json, csv, math
import xml.etree.ElementTree as ET
OUT=Path(__file__).resolve().parent
ns={'s':'http://www.w3.org/2000/svg'}
old=ET.parse(OUT.parent/'august-recap/PACIFIC August 2026 Recap.svg')
data=json.loads((OUT/'game-log-source.json').read_text())
rows=[dict(zip(data['values'][0],r)) for r in data['values'][2:34]]
points=list(csv.DictReader((OUT/'cumulative-verification.csv').open()))
for i,p in enumerate(points):
    t={k:sum(r[k] or 0 for r in rows[:i+1]) for k in ['H','AB','BB','HBP','SF','2B','3B','HR']}
    rates={'AVG':t['H']/t['AB'],'OBP':(t['H']+t['BB']+t['HBP'])/(t['AB']+t['BB']+t['HBP']+t['SF']),'SLG':(t['H']+t['2B']+2*t['3B']+3*t['HR'])/t['AB']}
    rates['OPS']=rates['OBP']+rates['SLG']
    for k,v in rates.items(): assert math.isclose(v,float(p[k]),abs_tol=1e-14)
for metric in ['AVG','OBP','SLG','OPS']:
    root=ET.parse(OUT/f'August-{metric}.svg')
    assert len(root.findall('.//s:circle',ns))==32
    a=old.find(f'.//s:g[@id="cumulative-july-august-mlb-{metric.lower()}"]/s:polyline',ns)
    b=root.find('.//s:polyline',ns)
    aa=[tuple(map(float,s.split(','))) for s in a.get('points').split()]
    bb=[tuple(map(float,s.split(','))) for s in b.get('points').split()]
    changed=[i+1 for i,(u,v) in enumerate(zip(aa,bb)) if abs(u[1]-v[1])>.001]
    print(metric, '32 points verified; points changed from saved SVG:', changed)
print('All 128 cumulative rates independently verified.')
