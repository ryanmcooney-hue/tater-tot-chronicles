const fs = require('node:fs');
const path = require('node:path');
const root = path.resolve(__dirname, '..');
const read = name => fs.readFileSync(path.join(root, name), 'utf8');
const write = (name, html) => fs.writeFileSync(path.join(root, name), html);
const template = read('issue.html');
const match = template.match(/const DATA=(\{.*?\});let n=/s);
if (!match) throw new Error('Expected publication DATA in issue.html');
// DATA keys retain historical URL identities; n is the number printed in the artwork.
const data = JSON.parse(match[1]);
const issues = Object.keys(data).sort((a,b) => Number(a)-Number(b)).map(key => ({legacy:Number(key), ...data[key]}));
// Targeted additions preserve previously published pages.
const onlyArg=process.argv.find(arg=>arg.startsWith('--only='));
const only=onlyArg?Number(onlyArg.split('=')[1]):null;
if(only!==null && !issues.some(x=>!x.supplement&&x.n===only)) throw new Error('Unknown issue: '+only);
const recaps = JSON.parse(read('data/recaps.json'));
const sizes = JSON.parse(read('data/publication-images.json'));
const escape = value => String(value).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const urlPath = value => value.split('/').map(encodeURIComponent).join('/');
const base = 'https://tatertotchronicles.com/';
const label = x => x.id ? x.date + ' Recap' : x.supplement ? 'Futures Game · Supplemental Edition' : 'Issue ' + x.n;
const checkAsset = value => { if (!fs.existsSync(path.join(root,value))) throw new Error('Missing asset: '+value); };
const textAt = (html,id,value) => html.replace(new RegExp('(<[^>]+\\bid="'+id+'"[^>]*>)[^<]*(</[^>]+>)'),(_,a,b)=>a+escape(value)+b);
const attrAt = (html,id,attr,value) => html.replace(new RegExp('<[^>]+\\bid="'+id+'"[^>]*>'), tag => {
  const pattern = new RegExp('\\s'+attr+'="[^"]*"');
  return tag.replace(pattern,'').replace(/>$/, ' '+attr+'="'+escape(value)+'">');
});
const labelFor = x => x.id ? x.date+' Recap' : x.supplement ? 'Futures Game Supplemental Edition' : 'PACIFIC Issue '+x.n;
function page(x, previous, next) {
  for (const asset of [x.image,x.thumbnail,x.socialImage||x.image]) checkAsset(asset);
  const title = `${label(x)} · ${x.title} | Tater Tot Chronicles`;
  const description = `${label(x)}${x.id?'':' · '+x.date}. ${x.title}.`;
  const canonical = base + x.url;
  let html = template.replace(/<script>const DATA=.*?<\/script>/s, '').replace(/<noscript>.*?<\/noscript>/s,'');
  html = html.replace(/<title>.*?<\/title>/,'<title>'+escape(title)+'</title>')
    .replace(/<meta name="description" content="[^"]*">/,'<meta name="description" content="'+escape(description)+'">');
  const metadata = [['property','og:title',title],['property','og:description',description],['property','og:image',base+urlPath(x.socialImage||x.image)],['property','og:url',canonical],['property','og:type','article'],['name','twitter:card','summary_large_image'],['name','twitter:title',title],['name','twitter:description',description],['name','twitter:image',base+urlPath(x.socialImage||x.image)],['name','twitter:url',canonical]];
  html = html.replace('</head>', metadata.map(([attr,key,value])=>`<meta ${attr}="${key}" content="${escape(value)}">`).join('\n')+'\n<link rel="canonical" href="'+canonical+'">\n</head>');
  html = textAt(html,'ikicker','PACIFIC · '+label(x));
  html = textAt(html,'ititle',x.title);
  html = attrAt(textAt(html,'idate',x.date),'idate','datetime',x.dateISO);
  html = attrAt(attrAt(html,'issueimg','src',urlPath(x.image)),'issueimg','alt',`${labelFor(x)} — ${x.title}`);
  const dimensions=sizes[x.image];
  for (const key of ['width','height']) html=attrAt(html,'issueimg',key,dimensions[key]);
  for (const id of ['full-top','full']) html=attrAt(html,id,'href',urlPath(x.image));
  if (x.id) {
    html=attrAt(textAt(html,'back','Back to monthly recaps'),'back','href','recaps.html');
    html=html.replace('class="active" href="archive.html"','href="archive.html"').replace('class="" href="recaps.html"','class="active" aria-current="page" href="recaps.html"');
  }
  for (const [id,neighbor,direction] of [['prev',previous,'Previous'],['next',next,'Next']]) {
    if (neighbor) html=attrAt(textAt(html,id,direction+(x.id?' recap':' publication')),id,'href',neighbor.url);
    else html=html.replace(new RegExp('<a[^>]+id="'+id+'"[^>]*>.*?</a>'),'');
  }
  return html;
}
function card(x) {
  const s=sizes[x.thumbnail];
  return `<a class="archivecard"${x.id?' id="'+x.id+'"':''} href="${x.url}"><img src="${urlPath(x.thumbnail)}" alt="${escape(labelFor(x)+' — '+x.title)}" width="${s.width}" height="${s.height}" loading="lazy" decoding="async"><div class="copy"><div class="kicker">${escape(x.id?x.date:label(x)+' · '+x.date)}</div><h2>${escape(x.title)}</h2></div></a>`;
}
function replaceGrid(name, cards) {
  const html=read(name);
  if (!html.includes('<!-- publications:start -->')) throw new Error('Missing publication region in '+name);
  write(name,html.replace(/<!-- publications:start -->.*?<!-- publications:end -->/s,'<!-- publications:start -->\n<div class="archivegrid">'+cards.join('\n')+'</div>\n<!-- publications:end -->'));
}
for (let i=0;i<issues.length;i++) {
  const x=issues[i];
  if(only!==null && (x.supplement || x.n!==only)) continue;
  if (!x.supplement && (!Number.isInteger(x.n)||x.n<1)) throw new Error('Invalid printed issue number');
  const html=page(x,issues[i-1],issues[i+1]);
  write(x.url,html);
  const old='issue-'+x.legacy+'.html';
  if (old!==x.url) {
    // Preserve a readable no-JavaScript fallback and the canonical social metadata.
    write(old,html.replace('</head>','<meta http-equiv="refresh" content="0; url='+x.url+'">\n</head>'));
  }
}
for (let i=0;only===null && i<recaps.length;i++) write(recaps[i].url,page(recaps[i],recaps[i-1],recaps[i+1]));
replaceGrid('archive.html',issues.slice().reverse().map(card));
if(only===null) replaceGrid('recaps.html',recaps.slice().reverse().map(card));
let home=read('index.html');
if (only===null && home.includes('<!-- home-recaps:start -->')) {
  home=home.replace(/<!-- home-recaps:start -->.*?<!-- home-recaps:end -->/s,'<!-- home-recaps:start -->\n<div class="archivegrid">'+recaps.slice().reverse().map(card).join('\n')+'</div>\n<!-- home-recaps:end -->');
  write('index.html',home);
}
const regular=issues.filter(x=>!x.supplement);
const latest=regular[regular.length-1];
write('archive.html',read('archive.html').replace(/PACIFIC · Issues 1–\d+/, 'PACIFIC · Issues 1–'+latest.n));
home=home.replace(/(<section class="section" id="latest">[\s\S]*?<div class="archivegrid">)[\s\S]*?(<\/div><p><a class="btn ghost" href="archive.html">)/,(_,a,b)=>a+regular.slice(-3).reverse().map(card).join('')+b);
home=home.replace(/<a class="mobile-lead-card"[^>]*>[\s\S]*?<\/a>/g,block=>{
 if(!block.includes('mobile-lead-media issue')) return block;
 return block.replace(/href="[^"]*"/,'href="'+latest.url+'"').replace(/src="[^"]*"/,'src="'+urlPath(latest.thumbnail)+'"').replace(/alt="[^"]*"/,'alt="'+escape(labelFor(latest)+' — '+latest.title)+'"').replace(/(<div class="kicker">)[^<]*/,(_,a)=>a+escape(label(latest)+' · '+latest.date)).replace(/(<h2>)[^<]*/,(_,a)=>a+escape(latest.title));
});
write('index.html',home);
console.log(`Generated ${issues.length} weekly publications, ${recaps.length} recaps, and compatibility pages; refreshed publication grids.`);
