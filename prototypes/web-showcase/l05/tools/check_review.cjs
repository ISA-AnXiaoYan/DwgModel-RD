const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {pathToFileURL,fileURLToPath}=require('node:url');
const {chromium}=require(process.env.PLAYWRIGHT_MODULE||'playwright');

async function main(){
  const root=path.resolve(process.argv[2]||path.join(__dirname,'..'));
  const entry=pathToFileURL(path.join(root,'index.html')).href;
  const browser=await chromium.launch({channel:'chrome',headless:true});
  const cases=[],errors=[],outside=[];
  try{
    const context=await browser.newContext({offline:true,viewport:{width:1280,height:920}});
    const page=await context.newPage();
    page.on('pageerror',e=>errors.push(e.message));
    page.on('requestfailed',r=>errors.push(r.failure().errorText+' '+r.url()));
    page.on('request',r=>{
      const u=new URL(r.url());
      if(['data:','blob:'].includes(u.protocol))return;
      if(u.protocol!=='file:'||path.relative(root,fileURLToPath(u)).startsWith('..'))outside.push(r.url());
    });
    await page.goto(entry);
    await page.getByRole('link',{name:'独立核查'}).click();
    assert.equal(await page.locator('#fields tbody tr').count(),59);
    const links=await page.locator('section .links a').evaluateAll(els=>els.map(x=>x.href));
    const fields=await page.locator('#fields tbody tr a').evaluateAll(els=>els.map(x=>x.href));
    assert.equal(fields.length,118);
    for(const run of ['L05-F0','L05-I1']){
      await page.goto(entry+'?run='+run);
      await page.waitForFunction(()=>!!document.querySelector('#model'));
      const all=fields.filter(h=>new URL(h).searchParams.get('run')===run);
      assert.equal(all.length,59);
      const matches=await page.evaluate(links=>{
        const key=document.querySelector('#version').value;
        const batch=window.L05Models[key];
        const ev=window.L05Evidence.forDiscipline('structure').find(b=>b.runId===batch.runId);
        return links.map(h=>{
          const q=new URL(h).searchParams,guid=q.get('object'),field=q.get('field');
          const obj=batch.objects.find(o=>o.guid===guid);
          const row=ev.objects.find(o=>o.guid===guid);
          const name=field.replace(/^parameter\./,'');
          return !!obj && !!row?.fields.some(f=>f.name===field||(f.kind==='parameter'&&f.name===name));
        });
      },all);
      assert(matches.every(Boolean),run+' field table');
    }
    for(const href of [...links,fields[0],fields.at(-1)]){
      const query=new URL(href).searchParams;
      await page.goto(href);
      await page.locator('.native-identity').waitFor();
      const identity=await page.locator('.native-identity').innerText();
      assert(identity.includes(query.get('object')),query.toString());
      const field=query.get('field');
      if(field)assert(await page.locator('.l5ev-field[open]').count(),field);
      const source=query.get('source');
      if(source){
        assert(await page.locator('#paper').isVisible(),source);
        const selected=await page.locator('#paperContent select').first().inputValue();
        const ref=await page.evaluate(id=>window.L05Evidence.forDiscipline(
          document.querySelector('#discipline').value).at(-1).sources.find(s=>s.id===id)?.handle,selected);
        assert.equal(ref,source);
        const image=page.locator('#paperContent .l5ev-image img,#paperContent .l5ev-image image').first();
        await image.waitFor({state:'attached'});
        assert(await image.evaluate(async el=>{
          const b=new Image();b.src=el.getAttribute('src')||el.getAttribute('href');await b.decode();return b.naturalWidth>0;
        }));
      }
      cases.push({run:query.get('run'),object:query.get('object'),field,source});
    }
    await page.goto(entry+'?run=L05-I1&object=L05-B-0001');
    await page.locator('.native-identity').waitFor();
    await page.locator('#discipline').selectOption('architecture');
    await page.waitForFunction(()=>document.querySelector('#stageStatus').innerText.includes('706'));
    assert(!new URL(page.url()).searchParams.has('object'));
    assert(!await page.locator('.native-identity').count());
    await page.setViewportSize({width:390,height:844});
    await page.getByRole('link',{name:'独立核查'}).click();
    assert(await page.locator('#usage a').count()===2);
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth));
    assert.deepEqual(errors,[]);assert.deepEqual(outside,[]);
    console.log(JSON.stringify({browser:browser.version(),offline:true,fieldRows:59,
      boundFieldLinks:118,cases,versionSwitchClearsObject:true,mobileWidth:390,
      externalRequests:0,browserErrors:errors},null,2));
  }finally{await browser.close();}
}
main().catch(e=>{console.error(e);process.exitCode=1;});
