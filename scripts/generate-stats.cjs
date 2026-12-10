// Rebuild the statistics page from a read-only snapshot of PUBLISHED game rows.
// Never fetch an entire live season automatically: later games may be unpublished.
const fs = require('node:fs');
const path = require('node:path');
const root=path.resolve(__dirname,'..');
const read=name=>fs.readFileSync(path.join(root,name),'utf8');
const source=JSON.parse(read('data/published-game-log.json'));
const data=JSON.parse(read('issue.html').match(/const DATA=(\{.*?\});let n=/s)[1]);
const issues=Object.values(data).filter(x=>!x.supplement);
const columns=['G','AB','R','H','2B','3B','HR','RBI','BB','SO','SB','HBP','SF','AVG','OBP','SLG','OPS'];
const counts=columns.slice(1,13);
const esc=x=>String(x).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function dateOf(value) {
  // AA Game 6 retains the source's numeric month.day notation, 4.9 (April 9).
  if (value<1000) { const [m,d]=String(value).split('.'); return `2026-${m.padStart(2,'0')}-${d.padStart(2,'0')}`; }
  return new Date(Date.UTC(1899,11,30)+value*86400000).toISOString().slice(0,10);
}
const sheets=source.sheets.map(s=>({name:s.name,rows:s.rows.map(row=>{
  const r=Object.fromEntries(s.headers.map((k,i)=>[k,row[i]??0]));
  r.date=dateOf(r.Date);
  if (r.date>source.cutoff) throw new Error('Unpublished row in snapshot');
  return r;
})}));
function total(rows) {
  const t={G:rows.length};
  for (const k of counts) t[k]=rows.reduce((sum,r)=>sum+(r[k]||0),0);
  t.AVG=t.H/t.AB;
  t.OBP=(t.H+t.BB+t.HBP)/(t.AB+t.BB+t.HBP+t.SF);
  t.SLG=(t.H+t['2B']+2*t['3B']+3*t.HR)/t.AB;
  t.OPS=t.OBP+t.SLG;
  return t;
}
function row(label,rows,id='') {return {label,values:total(rows),id};}
function renderTable(id,title,rows,first='Period') {
  return `<div class="stats-table-scroll" role="region" aria-labelledby="${id}" tabindex="0"><table class="stats-table"><caption id="${id}">${title}</caption><thead><tr><th scope="col">${first}</th>${columns.map(c=>`<th scope="col">${c}</th>`).join('')}</tr></thead><tbody>${rows.map(r=>`<tr${r.id?' id="'+r.id+'"':''}><th scope="row">${r.label}</th>${columns.map(c=>'<td>'+ (r.values[c]==null?'—':(counts.includes(c)||c==='G'?r.values[c]:r.values[c].toFixed(3).replace(/^0\./,'.')))+'</td>').join('')}</tr>`).join('')}</tbody></table></div>`;
}
const issueLink=n=>{const x=issues.find(x=>x.n===n);return `<a href="${x.url}">Issue ${n}</a>`;};
const teams=['Arkansas Travelers · AA','Tacoma Rainiers · AAA','Seattle Mariners · MLB'];
const dates=['April 2–June 7','June 9–July 26','July 27–September 6'];
const season=sheets.map((s,i)=>row(teams[i]+`<span class="row-detail">${dates[i]} · ${issueLink([10,17,23][i])}</span>`,s.rows,['arkansas','tacoma','seattle'][i]));
const weekly=[];
for (let level=0;level<3;level++) {
  const boundaries=level===0?[[1,3],[2,9],[3,15],[4,21],[5,27],[6,33],[7,39],[8,45],[9,51],[10,57]]:level===1?[[11,6],[12,12],[13,18],[14,24],[15,30],[16,33],[17,39]]:[[18,7],[19,13],[20,19],[21,25],[22,31],[23,38]];
  let prev=0;
  weekly.push(boundaries.map(([n,last])=>{
    const games=sheets[level].rows.filter(r=>r.G>prev&&r.G<=last);prev=last;
    const opponents=[...new Set(games.map(r=>r.Opponent.replace(/_/g,' ').replace(/^vs\b/i,'vs.').replace(/^VS\b/,'vs.').replace(/@\s*/,'@ ')))];
    return row(issueLink(n)+`<span class="row-detail">${esc(opponents.join(' / '))}</span>`,games);
  }));
}
const monthNames={4:'April',5:'May',6:'June',7:'July',8:'August',9:'September'};
const monthly=[];
for (let month=4;month<=9;month++) for (let i=0;i<3;i++) {
  const rows=sheets[i].rows.filter(r=>Number(r.date.slice(5,7))===month);
  if(rows.length) monthly.push(row(`${monthNames[month]} · ${['AA','AAA','MLB'][i]}${month===9?' (through September 6)':''}`,rows));
}
const recapRows=[row('June · AA + AAA',sheets.slice(0,2).flatMap(s=>s.rows.filter(r=>r.date.startsWith('2026-06')))),row('<a href="recap-august.html">August recap · July 27–August 31 MLB</a>',sheets[2].rows.filter(r=>r.date<'2026-09-01'))];
// Counting totals must reconcile independently across both period breakdowns.
for (let i=0;i<3;i++) for (const k of ['G',...counts]) {
  if(weekly[i].reduce((sum,r)=>sum+r.values[k],0)!==season[i].values[k]) throw new Error('Weekly reconciliation: '+teams[i]+' '+k);
  const monthlyTotal=Array.from({length:6},(_,m)=>total(sheets[i].rows.filter(r=>Number(r.date.slice(5,7))===m+4))).reduce((sum,r)=>sum+r[k],0);
  if(monthlyTotal!==season[i].values[k]) throw new Error('Monthly reconciliation: '+teams[i]+' '+k);
}
// Published aggregate extension: no unpublished or invented individual game rows.
const supplement=JSON.parse(read('data/published-issue-24-stats.json'));
let publication='<a href="assets/30Issue24.webp">Issue 24 · A Tale of Two Sweeps</a>';
for(const k of ['G','AB','R','H','2B','3B','HR','RBI','BB','SO','SB']) {
 if(season[2].values[k]+supplement.week[k]!==supplement.season[k]) throw new Error('Issue 24 reconciliation: '+k);
}
season[2]={id:'seattle',label:teams[2]+'<span class="row-detail">July 27–September 13 · '+publication+'</span>',values:supplement.season};
weekly[2].push({label:publication+'<span class="row-detail">vs. Texas Rangers / @ Athletics · September 8–13</span>',values:supplement.week});
const september=monthly.find(r=>r.label.startsWith('September · MLB'));
for(const k of ['G','AB','R','H','2B','3B','HR','RBI','BB','SO','SB']) september.values[k]+=supplement.week[k];
september.label='September · MLB (through September 13)';
september.values.HBP=null;september.values.SF=null;september.values.OBP=null;september.values.OPS=null;
september.values.AVG=september.values.H/september.values.AB;
september.values.SLG=(september.values.H+september.values['2B']+2*september.values['3B']+3*september.values.HR)/september.values.AB;

const issue25=JSON.parse(read('data/published-issue-25-stats.json'));
publication='<a href="assets/31Issue25.webp">Issue 25 · Tater Breaks Out, M&#39;s Make the Playoffs</a>';
for(const k of ['G','AB','R','H','2B','3B','HR','RBI','BB','SO','SB']) {
 if(season[2].values[k]+issue25.week[k]!==issue25.season[k]) throw new Error('Issue 25 reconciliation: '+k);
 september.values[k]+=issue25.week[k];
}
season[2]={id:'seattle',label:teams[2]+'<span class="row-detail">July 27–September 20 · '+publication+'</span>',values:issue25.season};
weekly[2].push({label:publication+'<span class="row-detail">@ Los Angeles Angels / @ Colorado Rockies · September 14–20</span>',values:issue25.week});
september.label='September · MLB (through September 20)';
const issue26=JSON.parse(read('data/published-issue-26-stats.json'));
publication='PACIFIC Issue 26 · Launching into the Playoffs';
for(const k of ['G','AB','R','H','2B','3B','HR','RBI','BB','SO','SB']) {
 if(season[2].values[k]+issue26.week[k]!==issue26.season[k]) throw new Error('Issue 26 reconciliation: '+k);
 september.values[k]+=issue26.week[k];
}
season[2]={id:'seattle',label:teams[2]+'<span class="row-detail">July 27–September 27 · '+publication+'</span>',values:issue26.season};
weekly[2].push({label:publication+'<span class="row-detail">vs. Houston Astros / vs. Los Angeles Angels · September 22–27</span>',values:issue26.week});
september.label='September · MLB (through September 27)';
september.values.AVG=september.values.H/september.values.AB;
september.values.SLG=(september.values.H+september.values['2B']+2*september.values['3B']+3*september.values.HR)/september.values.AB;

let old=read('stats.html');
old=old.replace(/<style>.*?<\/style>/s,'<link rel="stylesheet" href="stats.css">');
old=old.replace(/<meta name="description" content="[^"]*">/,'<meta name="description" content="Tater Tot McGee’s corrected 2026 AA, AAA and MLB statistics through September 27, 2026, covered by PACIFIC Issue 26.">');
let main='<main><section class="pagehero"><div class="wrap"><div class="kicker">The season in numbers</div><h1 class="h1">Tater Tot McGee — 2026 Statistics</h1><p class="dek" id="issue-26">Through September 27, 2026 · '+publication+'.</p><p class="stats-note">Seattle won the AL West at 94–68, six games ahead of Texas (88–74). The Mariners host the Rangers in the Wild Card Series on September 30 and October 1, with Game 3 on October 2 if needed.</p><p class="stats-note">Regular-season totals from the corrected Tater Game Log through September 6, extended with the published Issues 24–26 stat boxes through September 27. The Futures Game exhibition is excluded.</p>'+renderTable('season-heading','2026 season by level',season,'Team')+'</div></section>';
for(let i=0;i<3;i++) main+=`<section id="${['arkansas-series','series-stats','mlb-weekly'][i]}"${i%2===0?' class="section-soft"':''}><div class="wrap"><div class="kicker">${i===2?'Week by week':'Series by series'}</div><h2 class="h2">${teams[i]}</h2>`+renderTable('weekly-'+i,i===2?'Seattle weekly statistics':(i===0?'Arkansas':'Tacoma')+' series statistics',weekly[i],'Publication / Opponent')+'</div></section>';
main+='<section id="monthly-splits" class="section-soft"><div class="wrap"><div class="kicker">Month by month</div><h2 class="h2">Monthly Splits</h2><p class="stats-note">Calendar-month totals, separated by level. September includes the published September 8–27 aggregates. Complete HBP and SF totals are unreported for those weeks; incomplete totals and dependent monthly rates are shown as —.</p>'+renderTable('monthly-heading','2026 calendar-month splits',monthly)+
'<h3 class="h3 recap-coverage">Recap coverage</h3><p class="stats-note">June’s artwork combines AA and AAA. The August recap combines five July MLB games and 27 August MLB games; its 32-game line is different from the August-only split above.</p>'+renderTable('recap-heading','Combined periods shown in recap artwork',recapRows)+'</div></section>';
main+='<section id="sources"><div class="wrap"><h2 class="h2">Sources &amp; scoring</h2><p class="stats-note">Source: corrected Tater Game Log, read December 2, 2026; AA games 1–57, AAA games 1–39 and MLB games 1–38. Issue 24 supplies aggregate results for MLB games 39–44; its printed season totals reconcile with the prior counting totals. HBP and SF are not reported in Issue 24. Issue 25 supplies MLB games 45–50 and reconciles with Issue 24. Its article reports a sacrifice fly in Anaheim, but complete weekly HBP and SF totals are not supplied. Issue 26 supplies games 51–56. Each weekly counting total reconciles with the final regular-season line. Publication links identify the matching coverage. Game Log rates are calculated from counting totals; Issues 24–26 rates are preserved as printed. HBP = hit by pitch; SF = sacrifice fly; SO = strikeouts.</p><details class="source-discrepancies"><summary>Differences in preserved publication artwork</summary><p>The May recap prints 35 hits, 13 doubles, 3 home runs and 25 RBI, with a .299/.339/.522 line and .861 OPS. The corrected Game Log records 34 hits, 12 doubles, 4 home runs and 22 RBI: .298/.341/.509 and .850 OPS.</p><p>'+issueLink(13)+' prints 8 doubles and 3 home runs through 18 Tacoma games. The game rows and weekly series total 9 doubles and 2 home runs, yielding .260/.308/.466 and .773 OPS. These tables follow the Game Log; original artwork is preserved.</p></details></div></section></main>';
old=old.replace(/<main>.*?<\/main>/s,main);
fs.writeFileSync(path.join(root,'stats.html'),old);
const audit={cutoff:issue26.through,gameLogCutoff:source.cutoff,season:season.map((x,i)=>({team:teams[i],...x.values})),weekly:weekly.map((r,i)=>({team:teams[i],rows:r})),monthly,recapRows};
fs.mkdirSync(path.join(root,'outputs/website-maintenance'),{recursive:true});
fs.writeFileSync(path.join(root,'outputs/website-maintenance/stats-audit.json'),JSON.stringify(audit,null,2));
console.log('Generated statistics: 3 season rows, 26 weekly rows, '+monthly.length+' monthly splits; all counting totals reconcile.');
