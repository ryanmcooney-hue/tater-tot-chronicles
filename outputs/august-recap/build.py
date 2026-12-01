from pathlib import Path
import json, datetime, csv, base64, io, math
from PIL import Image, ImageFont
from xml.sax.saxutils import escape

OUT=Path(__file__).resolve().parent
ROOT=OUT.parent.parent
SOURCE='https://docs.google.com/spreadsheets/d/1MBZuMgHZ_RCwb889loWi94aOKomsa6QPFSZPEiIdHRM/edit'
data=json.loads((OUT/'game-log-source.json').read_text(encoding='utf8'))
headers=data['values'][0]
keys=['AB','R','H','RBI','BB','SO','HR','2B','3B','SB','HBP','SF']
rows=[]
for rowno,values in enumerate(data['values'][2:],3):
    r=dict(zip(headers,values))
    if not isinstance(r.get('Date'),(int,float)): continue
    r['Date']=datetime.datetime(1899,12,30)+datetime.timedelta(days=r['Date'])
    if not datetime.datetime(2026,7,27)<=r['Date']<=datetime.datetime(2026,8,31): continue
    r['source_row']=rowno
    # The source uses blank counting cells for zero; retain raw JSON separately.
    for k in keys: r[k]=int(r.get(k) or 0)
    rows.append(r)
assert len(rows)==32 and [r['G'] for r in rows]==list(range(1,33))
assert sum(r['Date'].month==7 for r in rows)==5
assert rows[0]['Date'].day==27 and rows[-1]['Date']==datetime.datetime(2026,8,31)

def rates(t):
    avg=t['H']/t['AB']; obp=(t['H']+t['BB']+t['HBP'])/(t['AB']+t['BB']+t['HBP']+t['SF'])
    slg=(t['H']+t['2B']+2*t['3B']+3*t['HR'])/t['AB']
    return dict(AVG=avg,OBP=obp,SLG=slg,OPS=obp+slg)
tot={k:0 for k in keys}; points=[]; discrepancies=[]
for r in rows:
    assert r['HR']+r['2B']+r['3B']<=r['H']<=r['AB']
    for k in keys: tot[k]+=r[k]
    points.append(dict(game=r['G'],date=r['Date'].strftime('%Y-%m-%d'),**tot,**rates(tot)))
    for k,col in [('AVG','AVG'),('OBP','OBP'),('SLG','SLUG'),('OPS','OPS')]:
        if abs(rates(r)[k]-r[col])>1e-8: discrepancies.append([r['G'],k,r[col],rates(r)[k]])
assert not discrepancies
assert tot==dict(AB=116,R=11,H=24,RBI=16,BB=10,SO=43,HR=3,**{'2B':5,'3B':0},SB=7,HBP=5,SF=0)
streak=rows[11:20]
assert all(r['H'] for r in streak) and not rows[10]['H'] and not rows[20]['H']
assert sum(r['H'] for r in streak)==12 and sum(r['AB'] for r in streak)==33
best=max(rows,key=lambda r:rates(r)['OPS'])
assert best['G']==16
with (OUT/'july-august-mlb-chart-data.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=points[0].keys()); w.writeheader(); w.writerows(points)
(OUT/'source-audit.txt').write_text(f'Source: {SOURCE}\nSheet: Mariners 2026, rows 3–34 (Games 1–32). Read November 30, 2026.\nCoverage: July 27–August 31, 2026; July 5 games, August 27 games.\nOnly these individual MLB game rows enter totals and charts. Aggregate row 2 is excluded because it extends beyond August. September and minor-league data excluded.\nBlank counting-stat cells follow the source spreadsheet zero convention. Every computed game rate agrees with the corrected source rate.\n\n'+json.dumps(tot,indent=2)+'\n'+json.dumps(rates(tot),indent=2)+'\n\nAVG=H/AB. OBP=(H+BB+HBP)/(AB+BB+HBP+SF). SLG=(H+2B+2*3B+3*HR)/AB. OPS=OBP+SLG, rounded only for display.\n32 cumulative points per graph. Divider at 5.5, between July Game 5 and August Game 6.\nGame of the Month: August 13 at New York Yankees; 2-for-3, HR, 2 RBI, R, BB, SO, SB. 2.416667 OPS, highest in this coverage. Seattle won 8–2. Game Notes identifies first MLB HR.\nNine-game hit streak: August 8–18, Games 12–20, 12-for-33 (.364).\nJuly 30 first hit (double); July 31 first home game; August 4 first RBI (two). August 21 HR distance 441 ft and three RBI from Game Notes/counts.\nSupplementary context must not override corrected counting stats.\n',encoding='utf8')

NAVY='#0b174e'; TEAL='#006653'; LINE='#a9ccd8'; LIGHT='#e1e7eb'
parts=['<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="1536" height="1024" viewBox="0 0 1536 1024">','<title>PACIFIC August Recap — July 27–August 31, 2026 MLB</title>']
def rect(x,y,w,h,fill,stroke=None): parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}"'+(f' stroke="{stroke}"' if stroke else '')+'/>')
def line(x,y,x2,y2,color=LINE,width=1): parts.append(f'<line x1="{x}" y1="{y}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{width}"/>')
def text(s,x,y,size=18,color=NAVY,font='Arial',weight='normal',anchor='start'):
    if font=='Condensed': parts.append(f'<text transform="translate({x} {y}) scale(.77 1)" x="0" y="0" fill="{color}" font-family="Arial" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{escape(str(s))}</text>')
    else: parts.append(f'<text x="{x}" y="{y}" fill="{color}" font-family="{font}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{escape(str(s))}</text>')
def lines(ss,x,y,size=18,gap=26,**kwargs):
    for i,s in enumerate(ss): text(s,x,y+i*gap,size,**kwargs)
def pic(im,x,y,w,h):
    b=io.BytesIO(); im.save(b,format='PNG'); uri='data:image/png;base64,'+base64.b64encode(b.getvalue()).decode()
    parts.append(f'<image x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="xMidYMid meet" xlink:href="{uri}"/>')
def fmt(v): return f'{v:.3f}'.lstrip('0')
def banner(s,x,y,w,color=TEAL):
    if y==798: parts.append(f'<path d="M{x},{y+7} L{x+24},{y+1} L{x+w-29},{y} L{x+w},{y+7} L{x+w-16},{y+17} L{x+w-2},{y+23} L{x+w-42},{y+28} L{x+40},{y+28} L{x+11},{y+24} L{x+25},{y+19} Z" fill="{color}"/>')
    else: rect(x,y,w,32,color)
    text(s,x+w/2,y+24,26,'white','Condensed','bold','middle')
rect(0,0,1536,1024,'white')
text('PACIFIC',28,37,24,NAVY,'Condensed','bold'); line(122,21,122,42); text('AUGUST RECAP',141,37,24,TEAL,'Condensed','bold')
text('INCLUDING ALL JULY MLB APPEARANCES • 32 GAMES',28,63,14)
pic(Image.open(ROOT/'assets/pacific-recap-logo.png'),608,4,300,67)
text('TATER TOT CHRONICLES',1509,35,21,NAVY,'Condensed','bold','end'); text('SUMMER 2026',1509,63,21,TEAL,'Condensed','bold','end')
line(26,79,1510,79,TEAL,3)
april=Image.open(ROOT/'assets/april-recap.png')
mariners=april.crop((29,94,156,220))
pic(mariners,29,94,127,126); pic(april.crop((1019,94,1147,223)),1019,94,128,129)
headline='TATER’S BIG-LEAGUE BEGINNING'
hw=ImageFont.truetype('C:/Windows/Fonts/impact.ttf',96).getlength(headline)
parts.append(f'<text transform="translate(187 179) scale({817/hw} 1)" fill="{NAVY}" font-family="Impact" font-size="96">{headline}</text>')
text('From his July 27 debut through August 31: Tater’s first 32 games with Seattle.',197,221,20)
line(26,237,1149,237); line(1172,98,1172,967)

def chart(metric,x,y,w,h,maximum,step,color,large=False):
    parts.append(f'<g id="cumulative-july-august-mlb-{metric.lower()}">')
    for i in range(round(maximum/step)+1):
        v=i*step; yy=y+h-v/maximum*h
        line(x,yy,x+w,yy,LIGHT,.8); text(fmt(v),x-12,yy+4,13,NAVY,anchor='end')
    line(x,y,x,y+h,'#9ca6ae'); line(x,y+h,x+w,y+h,'#9ca6ae')
    divider=x+4.5*w/31
    parts.append(f'<line x1="{divider}" y1="{y}" x2="{divider}" y2="{y+h}" stroke="{TEAL}" stroke-width="1" stroke-dasharray="4 4" opacity=".65"/>')
    text('JULY',divider-8,y-8,11,TEAL,'Arial','bold','end'); text('AUGUST',divider+8,y-8,11,TEAL,'Arial','bold')
    coords=[(x+i*w/31,y+h-p[metric]/maximum*h) for i,p in enumerate(points)]
    parts.append('<polyline fill="none" stroke="'+color+'" stroke-width="2.2" points="'+' '.join(f'{a:.3f},{b:.3f}' for a,b in coords)+'"/>')
    for a,b in coords:
        parts.append(f'<circle cx="{a:.3f}" cy="{b:.3f}" r="{3 if large else 2}" fill="white" stroke="{color}" stroke-width="1.7"/>'); line(a,y+h,a,y+h+5,'#9ca6ae')
    for i in ([0,4,5,9,14,19,24,31] if large else [0,4,9,14,19,24,31]): text(i+1,x+i*w/31,y+h+20,12,anchor='middle')
    text('GAME',x-40,y+h+20,12,NAVY,'Condensed','bold')
    text('JULY–AUGUST',x+w/2,y+h+44,18,color,'Condensed','bold','middle')
    a,b=coords[-1]; bw=77 if large else 67
    parts.append(f'<polygon points="{a+10},{b} {a+22},{b-18} {a+bw},{b-18} {a+bw},{b+18} {a+22},{b+18}" fill="{color}"/>')
    text(fmt(points[-1][metric]),a+bw-6,b+9,28,'white','Condensed','bold','end')
    rect(x,245 if large else 564,83 if large else 65,34 if large else 29,color); text(metric,x+10,270 if large else 587,29,'white','Condensed','bold')
    parts.append('</g>')
chart('AVG',80,299,758,190,.3,.05,NAVY,True)
text('FINDING HIS FOOTING',1036,314,24,TEAL,'Condensed','bold','middle')
lines(['A nine-game hit streak','from August 8–18:','12-for-33 (.364).','His first MLB homer','came during that stretch.'],936,349,18,27)
text('CUMULATIVE JULY–AUGUST MLB STATS',1038,510,12,TEAL,'Condensed','bold','middle')
line(26,555,1149,555)
chart('OBP',72,617,255,118,.4,.1,TEAL)
chart('SLG',461,617,232,118,.4,.1,TEAL)
chart('OPS',828,617,240,118,.8,.2,NAVY)
line(410,568,410,773); line(773,568,773,773); line(26,793,1149,793)

text('JULY–AUGUST SLASH LINE',1344,116,23,TEAL,'Condensed','bold','middle'); line(1208,124,1493,124)
text(' / '.join(fmt(points[-1][m]) for m in ['AVG','OBP','SLG']),1344,178,48,NAVY,'Condensed','bold','middle')
text('AVG  /  OBP  /  SLG',1344,206,21,TEAL,'Condensed','bold','middle'); line(1220,218,1477,218,NAVY,1.5)
text(fmt(points[-1]['OPS']),1344,270,54,TEAL,'Condensed','bold','middle'); text('OPS',1344,301,24,NAVY,'Condensed','bold','middle')
banner('JULY–AUGUST AT A GLANCE',1192,315,304,NAVY)
for i,(label,value) in enumerate([('GAMES',32),('HITS',tot['H']),('DOUBLES',tot['2B']),('TRIPLES',tot['3B']),('HOME RUNS',tot['HR']),('RBI',tot['RBI']),('WALKS',tot['BB']),('STRIKEOUTS',tot['SO']),('STOLEN BASES',tot['SB'])]):
    yy=371+i*25; text(label,1200,yy,18,NAVY,'Condensed','bold'); text(value,1468,yy,19,NAVY,'Arial','bold','end'); line(1192,yy+9,1496,yy+9,LIGHT)
line(1192,588,1496,588); pic(april.crop((1423,594,1495,703)),1423,594,72,109)
text('FIRST MLB CHAPTER',1199,618,23,TEAL,'Condensed','bold')
text('5 JULY + 27 AUGUST',1199,651,29,NAVY,'Condensed','bold')
lines(['All 32 Mariners appearances,','from debut through August 31.'],1199,676,17,24)
banner('GAME OF THE MONTH',1192,713,304)
rect(1192,745,304,222,'white',LIGHT)
text('August 13 at New York',1344,774,23,TEAL,'Condensed','bold','middle')
lines(['2-for-3 (.667)','1 Home Run','1 Walk','1 Run'],1210,804,17,27)
lines(['2 RBI','1 Stolen Base','1 Strikeout','Seattle won 8–2'],1352,804,17,27)
text('First MLB HR; highest OPS in the 32 games.',1344,918,13,NAVY,anchor='middle')
text(fmt(rates(best)['OPS'])+' OPS',1344,953,29,TEAL,'Arial','bold','middle')

pic(mariners,35,810,162,161)
rect(223,803,473,164,'white',LIGHT); banner('JULY–AUGUST HIGHLIGHTS',235,798,449)
line(457,839,457,953,LIGHT); line(236,898,684,898,LIGHT)
for x,y,title,body in [(288,847,'FIRST BIG-LEAGUE HIT',['July 30: a double to left','against the Dodgers.']), (520,847,'NINE STRAIGHT',['Aug. 8–18: 12-for-33 (.364)','over a nine-game hit streak.']), (288,920,'FIRST MLB HOMER',['Aug. 13 at the Yankees:','2-for-3, HR, 2 RBI and a steal.']), (520,920,'441-FOOT BLAST',['Aug. 21 vs. Chicago:','two-run HR and three RBI.'])]:
    text(title,x,y,16,TEAL,'Condensed','bold'); lines(body,x,y+19,12,15)
parts.append(f'<path d="M258 838 C266 850 269 850 265 862 C277 856 277 869 271 878 C265 891 245 886 244 873 C241 863 250 854 249 849 C251 854 255 855 255 860 C260 853 260 845 258 838 Z" fill="{TEAL}"/>')
rect(478,842,29,35,TEAL); rect(481,850,23,24,'white'); text('9',492,870,23,TEAL,'Arial','bold','middle'); line(484,837,484,846,TEAL,4); line(502,837,502,846,TEAL,4)
for xx,yy,hh in [(240,936,15),(252,925,26),(264,914,37)]: rect(xx,yy,9,hh,TEAL)
for rr in [17,11,5]: parts.append(f'<circle cx="491" cy="934" r="{rr}" fill="none" stroke="{TEAL}" stroke-width="2"/>')
parts.append(f'<path d="M490 935 L511 914 M503 913 L512 912 L511 921" fill="none" stroke="{TEAL}" stroke-width="4"/>')
rect(718,803,431,164,'white',LIGHT); banner('KEY JULY–AUGUST MILESTONES',730,798,407)
for i,(date,copy) in enumerate([('JUL 27','MLB debut at Texas.'),('JUL 30','First MLB hit: double at Los Angeles.'),('JUL 31','Home debut at T-Mobile Park.'),('AUG 4','First MLB RBI: drove in two vs. Detroit.'),('AUG 13','First MLB home run at New York.')]):
    yy=846+i*25; text(date,733,yy,15,TEAL,'Condensed','bold'); text(copy,815,yy,13); line(730,yy+9,1137,yy+9,LIGHT)
parts.append(f'<path d="M22 980 H1388 L1374 1016 H22 Z" fill="{NAVY}"/>')
text('MAJOR LEAGUE BASEBALL STATS',35,1005,21,'white','Condensed','bold')
parts.append(f'<circle cx="410" cy="998" r="7" fill="{TEAL}"/>')
text('JULY 27–AUGUST 31, 2026',435,1005,21,'white','Condensed','bold')
for cx in [1252,1295,1337]:
    vertices=[(cx+(14 if i%2==0 else 5.5)*math.cos(-math.pi/2+i*math.pi/5),998+(14 if i%2==0 else 5.5)*math.sin(-math.pi/2+i*math.pi/5)) for i in range(10)]
    parts.append('<polygon points="'+' '.join(f'{a},{b}' for a,b in vertices)+f'" fill="{TEAL}"/>')
for i in range(5):
    x=1390+i*23; parts.append(f'<path d="M{x} 1016 l14 -36 h12 l-14 36 Z" fill="{TEAL if i%2==0 else NAVY}"/>')
text('Source: corrected Google Sheets Game Log • Mariners 2026 • Games 1–32 • July 27–August 31, 2026',28,975,9,'#526879')
parts.append('</svg>')
(OUT/'PACIFIC August 2026 Recap.svg').write_text('\n'.join(parts),encoding='utf8')
print(json.dumps({'games':len(rows),'totals':tot,'rates':rates(tot),'stored_rate_discrepancies':discrepancies,'game_of_month':best['Date'].isoformat()},indent=2))
