"""Check local links, publication identity, source totals and preserved assets."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit,unquote
from fractions import Fraction
from datetime import datetime,timedelta
import hashlib,json,re

root=Path(__file__).resolve().parents[1]
out=root/'outputs/website-maintenance'
class Document(HTMLParser):
    def __init__(self,text):
        super().__init__();self.elements=[];self.feed(text)
    def handle_starttag(self,tag,attrs): self.elements.append((tag,dict(attrs)))
def read(p):return p.read_text(encoding='utf-8')
pages={p.name:Document(read(p)) for p in root.glob('*.html')}
errors=[];links=0
for name,doc in pages.items():
    ids=[a['id'] for _,a in doc.elements if 'id' in a]
    if len(ids)!=len(set(ids)):errors.append(name+': duplicate IDs')
    for tag,a in doc.elements:
        value=a.get('href') if tag in ['a','link'] else a.get('src') if tag in ['img','script'] else None
        if not value:continue
        url=urlsplit(value)
        if url.scheme or url.netloc:continue
        target=root/unquote(url.path) if url.path else root/name
        links+=1
        if not target.exists():errors.append(name+': missing '+value)
        elif url.fragment and target.name in pages:
            if url.fragment not in {a.get('id') for _,a in pages[target.name].elements}:errors.append(name+': missing anchor '+value)
source=json.loads(read(root/'data/published-game-log.json'))
counts=['AB','R','H','2B','3B','HR','RBI','BB','SO','SB','HBP','SF']
expected=[dict(G=57,AB=230,R=23,H=66,HR=6,RBI=42,BB=17,SO=14,SB=12,HBP=3,SF=4),dict(G=39,AB=166,R=17,H=45,HR=6,RBI=29,BB=7,SO=14,SB=5,HBP=0,SF=2),dict(G=38,AB=140,R=14,H=31,HR=6,RBI=23,BB=12,SO=49,SB=7,HBP=6,SF=0)]
audit=json.loads(read(out/'stats-audit.json'))
for index,sheet in enumerate(source['sheets']):
    rows=[dict(zip(sheet['headers'],r)) for r in sheet['rows']]
    assert [r['G'] for r in rows]==list(range(1,expected[index]['G']+1))
    totals={k:sum(r.get(k,0) or 0 for r in rows) for k in counts};totals['G']=len(rows)
    for k,v in expected[index].items(): assert totals[k]==v,(sheet['name'],k,v,totals[k])
    for k,v in totals.items():assert audit['season'][index][k]==v
    rates={'AVG':Fraction(totals['H'],totals['AB']),'OBP':Fraction(totals['H']+totals['BB']+totals['HBP'],totals['AB']+totals['BB']+totals['HBP']+totals['SF']),'SLG':Fraction(totals['H']+totals['2B']+2*totals['3B']+3*totals['HR'],totals['AB'])}
    rates['OPS']=rates['OBP']+rates['SLG']
    for k,v in rates.items():assert abs(audit['season'][index][k]-float(v))<1e-12
data=json.loads(re.search(r'const DATA=(\{.*?\});let n=',read(root/'issue.html')).group(1))
assert [x['n'] for x in data.values() if not x['supplement']]==list(range(1,24))
assert data['16']['supplement'] and data['16']['n'] is None
for x in list(data.values())+json.loads(read(root/'data/recaps.json')):
    doc=pages[x['url']];by_id={a.get('id'):a for _,a in doc.elements}
    for id in ['full-top','full','issueimg']:assert unquote(by_id[id].get('href',by_id[id].get('src')))==x['image']
    assert 'For the best reading experience, open the full-resolution image to zoom in on articles, statistics and advertisements.' in read(root/x['url'])
    assert '<p class="dek"' not in read(root/x['url'])
    assert any(a.get('rel')=='canonical' and a['href'].endswith(x['url']) for _,a in doc.elements)
concurrent=json.loads(read(out/'concurrent-asset-change.json')) if (out/'concurrent-asset-change.json').exists() else {}
for name,digest in json.loads(read(out/'preserved-files.json')).items():
    expected_digest=concurrent['sha256'] if concurrent.get('file')==name else digest
    assert hashlib.sha256((root/name).read_bytes()).hexdigest()==expected_digest,'Changed protected file: '+name
photos=pages['photos.html']
assert len([a for tag,a in photos.elements if tag=='figure' and a.get('class')=='photo'])==42
for tag,a in photos.elements:
    if tag=='img':assert a.get('width') and a.get('height'),a
assert not re.search(r'Issue 24\b',read(root/'index.html')+read(root/'archive.html')+read(root/'photos.html')+read(root/'stats.html'))
report={'htmlPages':len(pages),'localLinksAndAssets':links,'publishedGames':[57,39,38],'galleryPhotos':42,'preservedFiles':len(json.loads(read(out/'preserved-files.json'))),'errors':errors}
(out/'static-checks.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
if errors:raise SystemExit(1)
