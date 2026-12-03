const fs=require('node:fs');
const path=require('node:path');
const assert=require('node:assert/strict');
const {chromium}=require('C:/Users/user/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const root=path.resolve(__dirname,'..');
const output=path.join(root,'outputs/website-maintenance');
const base=process.env.SITE_PREVIEW_URL||'http://127.0.0.1:8765/';
const read=file=>fs.readFileSync(path.join(root,file),'utf8');
const issues=Object.entries(JSON.parse(read('issue.html').match(/const DATA=(\{.*?\});let n=/s)[1])).map(([legacy,x])=>({legacy:Number(legacy),...x}));
const recaps=JSON.parse(read('data/recaps.json'));
const publications=[...issues,...recaps];
const errors=[];
const results=[];
let activeBrowser;
const must=(condition,message)=>{if(!condition)errors.push(message);};
(async()=>{
  const browser=activeBrowser=await chromium.launch({headless:true,channel:'msedge'});
  const context=await browser.newContext();
  // Test locally without creating analytics traffic.
  await context.route('**/*',route=>new URL(route.request().url()).origin===new URL(base).origin?route.continue():route.abort());
  const page=await context.newPage();
  page.on('pageerror',e=>errors.push(e.message));
  if(process.argv.includes('--narrow')) {
    for(const width of [320,390]) {
      await page.setViewportSize({width,height:950});
      for(const file of ['index.html','stats.html','features.html','recap-august.html']) {
        await page.goto(base+file);
        await page.locator('img').evaluateAll(images=>Promise.all(images.filter(i=>{const r=i.getBoundingClientRect();return r.width&&r.height&&r.top<innerHeight&&r.bottom>0;}).map(i=>i.decode().catch(()=>{}))));
        const overflow=await page.evaluate(()=>({width:document.documentElement.scrollWidth,offenders:[...document.querySelectorAll('body *')].filter(e=>{const r=e.getBoundingClientRect();return r.width>0&&r.right>innerWidth+1&&!e.closest('.navrow,.stats-table-scroll');}).slice(0,15).map(e=>({tag:e.tagName,cls:e.className,right:e.getBoundingClientRect().right,text:e.textContent.slice(0,60)}))}));
        results.push({file,width,overflow:overflow.width>width});
        if(overflow.width>width)errors.push({file,width,...overflow});
        if(file==='index.html')await page.screenshot({path:path.join(output,'index-'+width+'.png')});
      }
    }
    await browser.close();
    fs.writeFileSync(path.join(output,'narrow-checks.json'),JSON.stringify({results,errors},null,2));
    console.log(JSON.stringify({results,errors},null,2));
    if(errors.length)process.exitCode=1;
    return;
  }
  for(const width of [1440,390]) {
    await page.setViewportSize({width,height:950});
    for(const file of ['index.html','archive.html','recaps.html','features.html','stats.html','career.html','photos.html','road-to-the-draft.html','mcgee-story.html','call-up.html',...publications.map(x=>x.url)]) {
      const response=await page.goto(base+file,{waitUntil:'load'});
      must(response.status()===200,file+' HTTP '+response.status());
      await page.locator('img').evaluateAll(images=>Promise.all(images.filter(i=>{const r=i.getBoundingClientRect();return r.width&&r.height&&r.top<innerHeight&&r.bottom>0;}).map(i=>i.decode().catch(()=>{}))));
      const result=await page.evaluate(()=>({
        overflow:document.documentElement.scrollWidth>innerWidth,
        broken:[...document.images].filter(i=>i.getBoundingClientRect().top<innerHeight&&i.getBoundingClientRect().bottom>0&&i.complete&&!i.naturalWidth).map(i=>i.getAttribute('src')),
        headings:document.querySelectorAll('h1').length
      }));
      must(!result.overflow,`${file} ${width}: horizontal page overflow`);
      must(!result.broken.length,`${file} ${width}: broken image ${result.broken}`);
      if(file!=='mcgee-story.html')must(result.headings===1,`${file}: expected one H1`);
      results.push({file,width,...result});
      if(['index.html','archive.html','recaps.html','features.html','stats.html','career.html','photos.html','pacific-issue-23.html','recap-august.html'].includes(file))
        await page.screenshot({path:path.join(output,file.replace('.html','')+'-'+width+'.png'),fullPage:['features.html','recaps.html'].includes(file)});
      if(file==='archive.html'||file==='recaps.html') {
        const cols=await page.locator('.archivegrid').evaluate(el=>getComputedStyle(el).gridTemplateColumns.split(' ').length);
        must(cols===(width===1440?3:1),file+' wrong grid at '+width);
      }
      if(file==='features.html') {
        const checks=await page.evaluate(()=>{
          const footer=document.querySelector('footer').getBoundingClientRect().top;
          return [...document.querySelectorAll('.feature-grid .feature-card')].map(c=>({bottom:c.getBoundingClientRect().bottom,copy:c.lastElementChild.getBoundingClientRect().bottom,footer,fit:getComputedStyle(c.querySelector('img')).objectFit}));
        });
        must(checks.every(c=>c.copy<=c.bottom+1&&c.bottom<c.footer&&c.fit==='contain'),'Feature overlap or crop at '+width);
      }
      if(file==='photos.html') {
        // Scroll normally to trigger native lazy loading, including multi-column photos.
        for(let y=0;y<await page.evaluate(()=>document.documentElement.scrollHeight);y+=650) {
          await page.evaluate(y=>scrollTo(0,y),y);
          await page.waitForTimeout(80);
        }
        await page.locator('.photo img').evaluateAll(images=>Promise.all(images.map(i=>i.decode().catch(()=>{}))));
        const gallery=await page.locator('.photo img').evaluateAll(images=>({count:images.length,broken:images.filter(i=>!i.complete||!i.naturalWidth).map(i=>i.src)}));
        must(gallery.count===42&&!gallery.broken.length,'Gallery loading at '+width+': '+JSON.stringify(gallery));
        await page.locator('#seattle-mariners').scrollIntoViewIfNeeded();
        await page.screenshot({path:path.join(output,'gallery-seattle-'+width+'.png')});
      }
    }
  }
  for(const x of publications) {
    await page.goto(base+x.url);
    for(const id of ['full-top','full']) must(decodeURIComponent(await page.locator('#'+id).getAttribute('href'))===x.image,x.url+' wrong full-resolution '+id);
    const actual=await page.locator('#issueimg').getAttribute('src');
    must(decodeURIComponent(actual)===x.image,x.url+' incorrect artwork');
  }
  for(const x of issues) {
    await page.goto(base+'issue-'+x.legacy+'.html');
    await page.waitForURL(base+x.url);
    must(await page.locator('#ititle').textContent()===x.title,'Legacy URL changed publication '+x.legacy);
    await page.goto(base+'issue.html?issue='+x.legacy);
    await page.waitForURL(base+x.url);
  }
  await page.goto(base+'pacific-issue-23.html');
  await page.locator('#prev').click();must(page.url()===base+'pacific-issue-22.html','Previous navigation');
  await page.locator('#next').click();must(page.url()===base+'pacific-issue-23.html','Next navigation');
  await page.locator('#back').click();must(page.url()===base+'archive.html','Archive navigation');
  await page.goto(base+'recap-august.html');
  await page.locator('#prev').click();must(page.url()===base+'recap-july.html','Recap previous navigation');
  await page.locator('#back').click();must(page.url()===base+'recaps.html','Recap archive navigation');
  await page.setViewportSize({width:320,height:850});
  for(const file of ['index.html','stats.html','features.html','recap-august.html']) {
    await page.goto(base+file);
    must(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'Narrow mobile overflow: '+file);
  }
  await browser.close();
  fs.writeFileSync(path.join(output,'browser-checks.json'),JSON.stringify({results,errors},null,2));
  console.log(`${results.length} desktop/mobile page checks; 29 artwork/button checks; 48 legacy-link checks; gallery, feature and navigation checks.`);
  if(errors.length){console.error(errors);process.exitCode=1;}else console.log('All browser checks passed.');
})().catch(async e=>{console.error(e);if(activeBrowser)await activeBrowser.close();process.exitCode=1;});
