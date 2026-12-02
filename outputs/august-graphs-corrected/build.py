from pathlib import Path
import json, datetime, csv, copy
import xml.etree.ElementTree as ET
from fractions import Fraction

OUT=Path(__file__).resolve().parent
ROOT=OUT.parent.parent
NS='http://www.w3.org/2000/svg'
ET.register_namespace('',NS)
def tag(n): return '{'+NS+'}'+n
data=json.loads((OUT/'game-log-source.json').read_text())
keys=['AB','R','H','RBI','BB','SO','HR','2B','3B','SB','HBP','SF','CS']
rows=[]
for values in data['values'][2:]:
    r=dict(zip(data['values'][0],values))
    date=datetime.date(1899,12,30)+datetime.timedelta(days=r['Date'])
    if datetime.date(2026,7,27)<=date<=datetime.date(2026,8,31):
        rows.append(dict(r,date=date.isoformat()))
assert len(rows)==32 and [r['G'] for r in rows]==list(range(1,33))
tot={k:0 for k in keys}; points=[]
for r in rows:
    for k in keys: tot[k]+=r[k] or 0
    tb=tot['H']+tot['2B']+2*tot['3B']+3*tot['HR']
    avg=Fraction(tot['H'],tot['AB'])
    obp=Fraction(tot['H']+tot['BB']+tot['HBP'],tot['AB']+tot['BB']+tot['HBP']+tot['SF'])
    slg=Fraction(tb,tot['AB'])
    points.append(dict(game=r['G'],date=r['date'],**tot,TB=tb,AVG=float(avg),OBP=float(obp),SLG=float(slg),OPS=float(obp+slg)))
source=ET.parse(ROOT/'outputs/august-recap/PACIFIC August 2026 Recap.svg').getroot()
specs={'AVG':(80,299,758,190,.3,(28,241,891,298)), 'OBP':(72,617,255,118,.4,(28,560,370,224)), 'SLG':(461,617,232,118,.4,(417,560,347,224)), 'OPS':(828,617,240,118,.8,(784,560,355,224))}
for metric,(x,y,w,h,maximum,bounds) in specs.items():
    group=copy.deepcopy(source.find(f".//{tag('g')}[@id='cumulative-july-august-mlb-{metric.lower()}']"))
    coords=[(x+i*w/31,y+h-p[metric]/maximum*h) for i,p in enumerate(points)]
    group.find(tag('polyline')).set('points',' '.join(f'{a:.6f},{b:.6f}' for a,b in coords))
    circles=group.findall(tag('circle')); assert len(circles)==32
    for circle,(a,b),p in zip(circles,coords,points):
        circle.set('cx',f'{a:.6f}'); circle.set('cy',f'{b:.6f}')
        ET.SubElement(circle,tag('title')).text=f"Game {p['game']} | {p['date']} | {metric} {p[metric]:.9f}"
    a,b=coords[-1]; bw=77 if metric=='AVG' else 67
    group.find(tag('polygon')).set('points',f'{a+10},{b} {a+22},{b-18} {a+bw},{b-18} {a+bw},{b+18} {a+22},{b+18}')
    labels=[e for e in group.findall(tag('text')) if e.get('fill')=='white']
    endpoint=labels[0]; endpoint.text=f"{points[-1][metric]:.3f}".lstrip('0')
    endpoint.set('transform',f'translate({a+bw-6} {b+9}) scale(.77 1)')
    bx,by,ww,hh=bounds
    svg=ET.Element(tag('svg'),width=str(ww),height=str(hh),viewBox=f'{bx} {by} {ww} {hh}',version='1.1')
    ET.SubElement(svg,tag('title')).text=f'Tater MLB cumulative {metric}, July 27–August 31, 2026'
    ET.SubElement(svg,tag('desc')).text='32 cumulative game points from corrected Tater Game Log, Mariners 2026 rows 3–34, read December 2, 2026. Original chart geometry and editable Arial text retained. July–August divider at Game 5.5.'
    svg.append(group)
    ET.ElementTree(svg).write(OUT/f'August-{metric}.svg',encoding='utf-8',xml_declaration=True)
    assert not svg.findall('.//'+tag('image'))
with (OUT/'cumulative-verification.csv').open('w',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=list(points[0])); writer.writeheader(); writer.writerows(points)
report={'coverage':'July 27–August 31, 2026','games':32,'totals':dict(tot,TB=points[-1]['TB'],PA=tot['AB']+tot['BB']+tot['HBP']+tot['SF']), 'rates':{k:points[-1][k] for k in specs}}
(OUT/'verification.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
