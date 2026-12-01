// Run with Node and Playwright: node tools/check_viewer.cjs [showcase folder]
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {fileURLToPath, pathToFileURL} = require('node:url');
const {chromium} = require(process.env.PLAYWRIGHT_MODULE || 'playwright');

async function checkVersion(page, root, run) {
  const url = pathToFileURL(path.join(root, 'l05/index.html'));
  url.searchParams.set('run', run.runId);
  await page.goto(url.href);
  await page.waitForFunction(() => document.querySelector('#stageStatus').textContent.match(/原生对象|已记录该次运行/));
  assert.equal(new URL(page.url()).searchParams.get('run'), run.runId);
  await page.locator('#about').click();
  const info = await page.locator('#infoContent').innerText();
  assert(info.includes(run.runId));
  if (run.modelSha256) assert(info.includes(run.modelSha256));
  await page.locator('#info form button').click();
  const facts = {run:run.runId, modelSha256:run.modelSha256, objects:run.objects};
  if (!run.objects) {
    assert(!await page.locator('#model').count());
    assert((await page.locator('#emptyTitle').innerText()).includes('未交付模型'));
    return {...facts, preservedNoModel:true};
  }
  const canvas=page.locator('#model');
  const screenshot=(await canvas.screenshot()).toString('base64');
  const candidatePixels = await canvas.evaluate(async (canvas,image) => {
    const bitmap=new Image();
    bitmap.src="data:image/png;base64,"+image;
    await bitmap.decode();
    const copy=document.createElement('canvas');
    copy.width=bitmap.naturalWidth;copy.height=bitmap.naturalHeight;
    const ctx=copy.getContext('2d');
    ctx.drawImage(bitmap,0,0);
    const box=canvas.getBoundingClientRect();
    const width=copy.width, height=copy.height;
    const pixels=ctx.getImageData(0,0,width,height).data;
    const hits=[];
    for(let y=Math.round(height*.15);y<height*.85;y+=5){
      for(let x=Math.round(width*.12);x<width*.88;x+=5){
        const i=(y*width+x)*4;
        if(pixels[i]>95 && pixels[i+1]>85 && pixels[i+2]>75)
          hits.push([box.left+x*box.width/width,box.top+y*box.height/height]);
      }
    }
    return Array.from({length:Math.min(20,hits.length)},(_,i)=>hits[Math.floor((i+.5)*hits.length/Math.min(20,hits.length))]);
  },screenshot);
  let picked=false;
  for(const [x,y] of candidatePixels) {
    await page.mouse.click(x,y);
    if(await page.locator('.native-identity').isVisible()) { picked=true; break; }
  }
  assert(picked, run.runId+' canvas picking');
  await page.locator('#details [data-action="clear"]').click();

  const sample = await page.evaluate(() => {
    const key = document.querySelector('#version').value;
    const model = window.L05Models[key];
    const evidence = window.L05Evidence.forDiscipline(model.discipline).find(e => e.runId === model.runId);
    const sources = new Map(evidence.sources.map(s => [s.id, s]));
    const objects = new Map(model.objects.map(o => [o.guid, o]));
    const candidates = evidence.objects.map(row => ({
      row,
      model:objects.get(row.guid),
      refs:[...(row.sources || []), ...(row.fields || []).flatMap(f => f.sources || [])].map(k=>sources.get(k)).filter(Boolean),
    })).filter(c => c.model && c.row.fields.length && c.refs.some(r=>Object.values(r.assets||{}).some(a=>a.image)));
    const c = candidates.find(c=>c.refs.some(r=>r.assets?.sheet?.image)) || candidates[0];
    const ref = c.refs.find(r=>r.assets?.sheet?.image) || c.refs.find(r=>Object.values(r.assets||{}).some(a=>a.image));
    return {guid:c.row.guid, ref:ref.id, count:objects.size, fieldCount:c.row.fields.length};
  });
  assert.equal(sample.count, run.objects);
  await page.locator('.bar [data-action="layers"]').click();
  await page.locator('#search').fill(sample.guid);
  await page.locator('#results button').first().click();
  assert((await page.locator('.native-identity').innerText()).includes(sample.guid));
  const fields = page.locator('#detailContent .l5ev-field');
  assert.equal(await fields.count(), sample.fieldCount);
  await fields.first().locator('summary').click();
  await page.locator('.bar [data-action="paper"]').click();
  const sources = page.locator('#paperContent select');
  if (await sources.count()) await sources.selectOption(sample.ref);
  async function checkDrawing() {
    const image = page.locator('#paperContent .l5ev-image img,#paperContent .l5ev-image image').first();
    await image.waitFor({state:'attached'});
    assert(await image.evaluate(async el=>{
      const decoded = new Image();
      decoded.src=el.getAttribute('src') || el.getAttribute('href');
      await decoded.decode();
      return decoded.naturalWidth>0;
    }));
  }
  await checkDrawing();
  const labels = await page.locator('#paperContent .l5ev-modes button').allTextContents();
  for (const label of labels.filter(x=>['整张图纸','整幅读取线稿'].includes(x))) {
    await page.getByRole('button', {name:label,exact:true}).click();
    await checkDrawing();
  }
  const paper = page.locator('#paperContent a').filter({hasText:'PDF'}).first();
  if (await paper.count()) {
    const target = fileURLToPath(await paper.getAttribute('href'));
    assert(fs.readFileSync(target).subarray(0,4).equals(Buffer.from('%PDF')));
  }
  await page.locator('.bar [data-action="paper"]').click();
  await page.locator('.bar [data-action="layers"]').click();
  await page.locator('#search').fill('');
  await page.locator('#fieldFilter').selectOption('xy');
  const locators = await page.locator('#results button').count();
  if (locators) {
    await page.locator('#results button').first().click();
    assert(await page.locator('.native-identity').isVisible());
  }
  return {...facts, canvasPick:picked, guid:sample.guid, fields:sample.fieldCount, drawingModes:labels, locatorObjects:locators};
}

async function main() {
  const root = path.resolve(process.argv[2] || path.join(__dirname,'../..'));
  const versions = JSON.parse(fs.readFileSync(path.join(root,'l05/versions.json'),'utf8'));
  const browser = await chromium.launch({channel:'chrome', headless:true});
  try {
    const context = await browser.newContext({offline:true, viewport:{width:1440,height:960}});
    const page = await context.newPage();
    const errors = [], requests = new Set();
    page.on('pageerror', e=>errors.push(e.message));
    page.on('requestfailed', req=>errors.push(req.url()+' '+req.failure().errorText));
    page.on('request', req=>requests.add(req.url()));
    const results=[];
    for (const run of versions) results.push(await checkVersion(page, root, run));
    for (const width of [390,820,1440]) {
      await page.setViewportSize({width,height:900});
      await page.goto(pathToFileURL(path.join(root,'index.html')).href);
      for (const [label,id] of [['结构 · 五层','L05-I1'],['建筑 · 五层',versions.at(-1).runId]]) {
        const target=page.getByRole('navigation',{name:'专业模型'}).getByRole('link',{name:label,exact:true});
        const rect=await target.boundingBox();
        assert(rect && rect.x>=0 && rect.x+rect.width<=width);
        await target.click();
        await page.waitForFunction(() => document.querySelector('#stageStatus').textContent.includes('原生对象'));
        assert.equal(new URL(page.url()).searchParams.get('run'),id);
        await page.getByRole('link',{name:'返回成果主页'}).click();
      }
    }
    for (const href of requests) {
      const u = new URL(href);
      if (u.protocol === 'data:' || u.protocol === 'blob:') continue;
      assert.equal(u.protocol, 'file:');
      const file=fileURLToPath(u);
      assert(!path.relative(root,file).startsWith('..') && fs.existsSync(file), file);
    }
    assert.deepEqual(errors, []);
    console.log(JSON.stringify({browser:browser.version(),offline:true,versions:results,
      navigationWidths:[390,820,1440], externalRequests:0, browserErrors:errors},null,2));
  } finally {
    await browser.close();
  }
}
main().catch(error=>{console.error(error);process.exitCode=1;});
