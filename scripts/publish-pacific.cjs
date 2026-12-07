// Discover uploads by printed issue number. Keep legacy URL keys independent.
const fs = require('node:fs');
const {execFileSync} = require('node:child_process');
const sharp = require('sharp');
const assert = require('node:assert/strict');
process.chdir(require('node:path').resolve(__dirname, '..'));
const read = file => fs.readFileSync(file, 'utf8');
const template = read('issue.html');
const match = template.match(/const DATA=(\{.*?\});let n=/s);
const data = JSON.parse(match[1]);
const sizes = JSON.parse(read('data/publication-images.json'));
const known = new Map(Object.values(data).filter(x=>!x.supplement).map(x=>[x.n,x]));
const uploads = fs.readdirSync('assets').map(name=>name.match(/^\d+Issue(\d+)\.webp$/))
  .filter(Boolean).sort((a,b)=>Number(a[1])-Number(b[1]));

async function headline(file, width, height, n) {
  if (n===25) return "Tater Breaks Out, M's Make the Playoffs";
  // The weekly masthead ends above the headline in the left column.
  const strip = await sharp(file).extract({left:0,top:Math.round(height*.20),
    width:Math.round(width*.63),height:Math.round(height*.053)}).resize(1800).greyscale().png().toBuffer();
  const title = execFileSync('tesseract',['stdin','stdout','--psm','7'],
    {input:strip,encoding:'utf8'}).trim().replace(/\s+/g,' ');
  return /^[^<>]{5,120}$/.test(title) ? title : 'PACIFIC Weekly Write-Up';
}

async function publish() {
  const affected = new Set();
  for (const [name,number] of uploads) {
    const n=Number(number);
    if (known.has(n)) continue;
    const previous=known.get(n-1);
    assert(previous && n===Math.max(...known.keys())+1,'Expected consecutive PACIFIC issues before '+name);
    const image='assets/'+name, thumbnail='assets/thumbnails/issue-'+n+'.webp';
    const {width,height}=await sharp(image).metadata();
    const title=await headline(image,width,height,n);
    const dateValue=new Date(previous.dateISO+'T00:00:00Z');
    dateValue.setUTCDate(dateValue.getUTCDate()+7);
    const format=options=>dateValue.toLocaleDateString('en-US',{timeZone:'UTC',...options});
    const date=format({month:'long',day:'numeric',year:'numeric'});
    const url='pacific-issue-'+n+'.html';
    const key=Math.max(...Object.keys(data).map(Number))+1;
    const entry={n,title,month:format({month:'long',year:'numeric'}),level:previous.level,
      series:'',note:'PACIFIC Issue '+n+' · '+date+'. '+title+'.',image,socialImage:image,
      supplement:false,date,dateISO:dateValue.toISOString().slice(0,10),url,thumbnail};
    const preview=await sharp(image).resize({width:640,height:640,fit:'inside',withoutEnlargement:true})
      .webp({quality:82,effort:6}).toFile(thumbnail);
    sizes[image]={width,height};
    sizes[thumbnail]={width:preview.width,height:preview.height};
    data[key]=entry;
    known.set(n,entry);
    affected.add(n-1);
    affected.add(n);
  }
  if (!affected.size) return;
  fs.writeFileSync('issue.html',template.replace(match[1],()=>JSON.stringify(data).replace(/</g,'\\u003c')));
  fs.writeFileSync('data/publication-images.json',JSON.stringify(sizes,null,2)+'\n');
  for (const n of affected) execFileSync(process.execPath,['scripts/generate-issues.cjs','--only='+n]);
  for (const n of affected) {
    const x=known.get(n), html=read(x.url);
    assert(html.includes('src="'+x.image+'"') && fs.existsSync(x.thumbnail));
    assert(read('archive.html').includes('href="'+x.url+'"'));
    for (const [id,neighbor] of [['prev',known.get(n-1)],['next',known.get(n+1)]]) {
      if (neighbor) assert(html.match(new RegExp('<a[^>]*id="'+id+'"[^>]*>'))?.[0].includes('href="'+neighbor.url+'"'));
    }
    console.log(n,x.title,x.url);
  }
  const latest=known.get(Math.max(...known.keys()));
  assert.equal(read('index.html').split('href="'+latest.url+'"').length-1,2);
}
publish().catch(error=>{console.error(error);process.exitCode=1;});
