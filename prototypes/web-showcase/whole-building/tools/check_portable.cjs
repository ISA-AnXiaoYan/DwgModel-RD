const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {pathToFileURL,fileURLToPath}=require('node:url');
const {chromium}=require(process.env.PLAYWRIGHT_MODULE||'playwright');

async function run(){
  const root=path.resolve(process.argv[2]||path.join(__dirname,'..'));
  const home=pathToFileURL(path.join(root,'index.html')).href;
  const index=JSON.parse(fs.readFileSync(path.join(root,'data/index.json'),'utf8'));
  const browser=await chromium.launch({channel:'chrome',headless:true});
  try{
    const ctx=await browser.newContext({offline:true,viewport:{width:1460,height:940}});
    const page=await ctx.newPage();page.setDefaultTimeout(20000);
    const errors=[],external=[],requests=new Set(),samples=[],scopeChecks=[];
    page.on('pageerror',e=>errors.push(e.message));
    page.on('requestfailed',r=>{if(r.failure()?.errorText!=='net::ERR_ABORTED')errors.push(r.failure()?.errorText+' '+r.url());});
    page.on('request',r=>{
      const u=new URL(r.url());if(['data:','blob:'].includes(u.protocol))return;
      if(u.protocol!=='file:'||path.relative(root,fileURLToPath(u)).startsWith('..'))external.push(r.url());
      requests.add(u.href);
    });
    async function ready(){
      await page.waitForFunction(()=>document.querySelector('#workspace')?.dataset.ready==='true');
    }
    async function select(id,value){await page.locator(id).selectOption(value);await ready();}
    await page.goto(home);await ready();
    assert(await page.locator('#model').isVisible());
    const overview={status:await page.locator('#viewStatus').innerText(),counts:await page.locator('#viewStats').innerText()};
    const classification={defaultSummary:await page.locator('#portableCounts').innerText()};
    await page.screenshot({path:path.join(root,'overview.png')});
    const canvas=page.locator('#model');
    const screenshot=(await canvas.screenshot()).toString('base64');
    const points=await canvas.evaluate(async(element,encoded)=>{
      const img=new Image();img.src='data:image/png;base64,'+encoded;await img.decode();
      const bitmap=document.createElement('canvas');bitmap.width=img.width;bitmap.height=img.height;
      const c=bitmap.getContext('2d');c.drawImage(img,0,0);
      const {data}=c.getImageData(0,0,img.width,img.height),rect=element.getBoundingClientRect();const hits=[];
      for(let y=Math.ceil(img.height*.15);y<img.height*.85;y+=5)for(let x=Math.ceil(img.width*.15);x<img.width*.85;x+=5){
        const i=(y*img.width+x)*4;if(data[i]>85&&data[i+1]>85&&data[i+2]>68)hits.push([rect.x+x*rect.width/img.width,rect.y+y*rect.height/img.height]);
      }
      const n=Math.min(12,hits.length);return Array.from({length:n},(_,i)=>hits[Math.floor((i+.5)*hits.length/n)]);
    },screenshot);
    for(const [x,y] of points){await page.mouse.click(x,y);if(await page.locator('#identity code').isVisible())break;}
    await page.locator('#identity code').waitFor();overview.canvasPickedGuid=await page.locator('#identity code').innerText();
    await page.locator('[data-cmd="only-references"]').click();await ready();
    assert.equal(await page.locator('#objectMode').inputValue(),'reference');
    classification.referenceCount=await page.locator('#matches').innerText();
    classification.afterReferences=await page.locator('#portableCounts').innerText();
    await page.locator('#objectList button').first().click();
    classification.referenceGuid=await page.locator('#identity code').innerText();
    await page.locator('[data-cmd="portable-unknown"]').click();
    assert.equal(await page.locator('#objectMode').inputValue(),'unknown');
    classification.pendingCount=await page.locator('#matches').innerText();
    await page.locator('#objectList button').first().click();
    classification.pendingGuid=await page.locator('#identity code').innerText();
    await page.locator('#identity [data-cmd="show-paper"]').click();
    await page.waitForFunction(()=>document.querySelector('#paperHost .be-paper-head')?.innerText.trim());
    classification.pendingSource=await page.locator('#paperHost .be-paper-head').innerText();
    await page.goto(home+'?list=unknown');await ready();
    assert.equal(await page.locator('#objectMode').inputValue(),'unknown');
    await page.locator('#uncertain').check();await ready();
    classification.aboveGroundOverlay=await page.locator('#portableCounts').innerText();
    await page.locator('#search').fill(classification.pendingGuid);await page.locator('#objectList button').first().click();
    classification.pendingStillUnplaced=!(await page.locator('#identity [data-cmd="frame"]').count());
    assert(classification.pendingStillUnplaced);
    await page.goto(home+'?list=reference');await ready();
    assert.equal(await page.locator('#objectMode').inputValue(),'reference');
    assert(await page.locator('#refs').isChecked());
    await page.goto(home);await ready();
    for(const d of ['structure','architecture','all']){
      await select('#disc',d);
      for(const u of ['FOUNDATION','B01','L01','L02','L03','L04','L05','RF','cross']){
        await select('#scope',u);
        const status=await page.locator('#viewStatus').innerText();
        const hasModel=await page.locator('#model').count()===1;
        if(!hasModel)assert(await page.locator('#empty').isVisible());
        scopeChecks.push({discipline:d,unit:u,hasModel,status});
      }
    }
    const firstChecks=[];
    for(const d of ['structure','architecture']){
      await select('#disc',d);
      for(const unit of ['FOUNDATION','B01','RF']){
        await select('#scope',unit);
        await select('#version','first');
        const hasModel=await page.locator('#model').count()===1;
        const info=hasModel?await page.locator('#viewStatus').innerText():await page.locator('#emptyText').innerText();
        assert(info.trim().length>0);firstChecks.push({discipline:d,unit,hasModel,info});
        await select('#version','current');
      }
    }
    for(const d of ['structure','architecture']){
      const m=index.models.find(x=>x.discipline===d&&x.ownerUnit==='L02'&&x.current&&x.evidencePack);
      if(!m)continue;
      await page.goto(home+'?'+new URLSearchParams({discipline:d,level:'L02',version:m.key}));
      await ready();assert.equal(await page.locator('#scope').inputValue(),'L02');
      assert.equal(await page.locator('#version').inputValue(),m.key);
      const sample=await page.evaluate(async key=>{
        const db=BuildingData.read(B01Disciplines),m=db.entries.find(e=>e.key===key);
        const bundle=await WholeEvidence.load(m),model=await B01ModelIO.load(m);
        let fallback=null;
        for(const o of model.objects){
          const row=bundle.objects[o.guid.toLowerCase()];
          if(!o.solid||!row?.fields?.length)continue;
          const refs=row.refs||[];
          const best=refs.find(k=>Object.values(bundle.sources[k]?.assets||{}).some(a=>a.pdf && a.image));
          const id=best||refs.find(k=>Object.values(bundle.sources[k]?.assets||{}).some(a=>a.image));
          if(id){
            const item={guid:o.guid,id:o.id,fields:row.fields.length,source:id};
            if(best)return item;
            if(!fallback)fallback=item;
          }
        }
        return fallback;
      },m.key);
      assert(sample,'no drawable/evidence-bound sample: '+m.key);
      const deep=new URL(home);deep.search=new URLSearchParams({discipline:d,unit:'L02',version:m.key,object:sample.guid});
      await page.goto(deep.href);await ready();await page.locator('#identity code').waitFor();
      assert.equal(await page.locator('#identity code').innerText(),sample.guid);
      await page.locator('#identity [data-cmd="show-paper"]').click();
      const pick=page.locator('#paperHost select');if(await pick.count())await pick.selectOption(sample.source);
      const img=page.locator('#paperHost svg image').first();
      async function decoded(){
        await page.waitForFunction(()=>!!document.querySelector('#paperHost svg image')?.getAttribute('href'));
        return await img.evaluate(async(el)=>{const i=new Image();i.src=el.getAttribute('href');await i.decode();return i.naturalWidth>0;});
      }
      assert(await decoded());
      const controls=page.locator('#paperHost button[aria-pressed]');
      const modes=await controls.allTextContents();assert(modes.length>0);
      const printed=controls.filter({hasText:/完整工程图|整张图纸|整张原图/});
      const full=await printed.count()?printed:controls.filter({hasText:/图框|整张|整图|整幅/});
      if(await full.count()){await full.first().click();assert(await decoded());}
      const pdf=page.locator('#paperHost a[href$=".pdf"]').first();
      const openedPDF=await pdf.count()>0;
      if(openedPDF)assert.equal(fs.readFileSync(fileURLToPath(await pdf.getAttribute('href'))).subarray(0,4).toString(),'%PDF');
      samples.push({...sample,discipline:d,unit:m.ownerUnit,run:m.runId,sha256:m.sha256,modes,openedPDF});
    }
    const review=new URL('review.html',home);await page.goto(review.href);
    const caseLinks=await page.locator('a[href*="object="]').evaluateAll(els=>els.map(x=>x.href));
    const reviewPicks=[];
    for(const href of caseLinks){
      const params=new URL(href).searchParams;
      await page.goto(href);await ready();await page.locator('#identity code').waitFor();
      const target=params.get('object');
      assert((await page.locator('#identity').innerText()).includes(target),params.toString());
      reviewPicks.push({discipline:params.get('discipline'),unit:params.get('unit'),object:target});
    }
    const independentCaseDeepLink=reviewPicks.length>0;
    await page.setViewportSize({width:390,height:844});await page.goto(home);await ready();
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    assert.deepEqual(errors,[]);assert.deepEqual(external,[]);
    const result={offline:true,browser:browser.version(),overview,classification,modelVersions:index.models.length,
      scopeChecks,firstChecks,samples,independentCaseDeepLink,reviewPicks,mobileWidth:390,
      applicationFiles:requests.size,externalRequests:external.length,browserErrors:errors};
    fs.writeFileSync(path.join(root,'browser-checks.json'),JSON.stringify(result,null,2)+'\n');
    console.log(JSON.stringify({versions:result.modelVersions,coverageChecks:scopeChecks.length,samples:samples.map(s=>s.id),overview,errors}));
  }finally{await browser.close();}
}
run().catch(error=>{console.error(error);process.exitCode=1;});
