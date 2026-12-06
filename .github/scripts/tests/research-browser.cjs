"use strict";
const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const fs = require("node:fs/promises");
const base = process.env.RESEARCH_URL || "http://127.0.0.1:8765";

async function main() {
  const browser = await chromium.launch({headless: true});
  const failures = [];
  try {
    for (const width of [375, 768, 1440]) {
      const context = await browser.newContext({viewport:{width,height:900},acceptDownloads:true,reducedMotion:"reduce"});
      const page = await context.newPage();
      page.on("pageerror", error => failures.push(error.message));
      for (const path of ["/research/","/research/projects/primedynamics/","/research/projects/complexitydynamics/","/research/search/"]) {
        const response = await page.goto(base + path);
        assert.equal(response.status(),200,path);
        assert.equal(await page.locator("h1").count(),1,path);
        const metrics = await page.evaluate(() => ({
          viewport:document.documentElement.clientWidth,
          page:document.documentElement.scrollWidth,
          load:performance.getEntriesByType("navigation")[0].duration,
          transfer:performance.getEntriesByType("navigation")[0].transferSize
        }));
        assert.ok(metrics.page <= metrics.viewport + 2, "Horizontal page overflow: "+path+" at "+width+" "+JSON.stringify(metrics));
        console.log(JSON.stringify({path,width,...metrics}));
      }
      await page.goto(base+"/research/search/?project=primedynamics");
      const filter=page.locator("[data-rp-filters]");
      await filter.waitFor({state:"visible"});
      assert.equal(await filter.locator('[name="project"]').inputValue(),"primedynamics");
      assert.ok(await page.locator("[data-rp-item]:visible").count()>=1);
      await filter.locator('[name="q"]').fill("unlikely-nonexistent-query");
      await page.locator("[data-rp-empty]").waitFor({state:"visible"});
      assert.equal(await page.locator("[data-rp-item]:visible").count(),0);
      const totalRecords=await page.locator("[data-rp-item]").count();
      await filter.locator('button[type="reset"]').click();
      await page.locator("[data-rp-empty]").waitFor({state:"hidden"});
      assert.equal(await page.locator("[data-rp-item]:visible").count(),totalRecords);
      assert.equal(await filter.locator('[name="project"]').inputValue(),"");
      assert.equal(await filter.locator('[name="q"]').inputValue(),"");
      assert.ok(!new URL(page.url()).searchParams.has("q"));
      assert.ok(!new URL(page.url()).searchParams.has("project"));
      const demos=[
        ["prime-gap-demo","10","4 primes"],
        ["binary-entropy-demo","0.5","1.00000000 bits"],
        ["primorial-wheel-demo","3","Modulus 30"],
        ["logistic-map-demo","4","final state"]
      ];
      for(const [id,input,expected] of demos){
        const response=await page.goto(base+"/research/lab/"+id+"/");
        assert.equal(response.status(),200);
        const form=page.locator("[data-rp-run]");
        await form.waitFor({state:"visible"});
        await form.locator('[name="value"]').fill(input);
        if(id==="logistic-map-demo"){
          await form.locator('[name="initial"]').fill("0.5");
          await form.locator('[name="steps"]').fill("3");
        }
        await form.locator('button[type="submit"]').click();
        assert.ok((await page.locator("[data-rp-output]").innerText()).includes(expected),id);
        assert.ok(await page.locator("[data-rp-table] tbody tr").count()>0,id);
        assert.equal(await page.locator("math").count(),1,id);
        const downloadPromise=page.waitForEvent("download");
        await page.locator("[data-rp-export]").click();
        const download=await downloadPromise;
        const csv=await fs.readFile(await download.path(),"utf8");
        assert.ok(csv.includes("\r\n"),id);
        if(id==="primorial-wheel-demo")assert.ok(csv.includes('"2","3"'),id);
      }
      await context.close();
    }
    const noJs=await browser.newContext({javaScriptEnabled:false,viewport:{width:375,height:900}});
    const page=await noJs.newPage();
    await page.goto(base+"/research/projects/primedynamics/");
    assert.ok(await page.locator("math").count()>=2);
    await page.goto(base+"/research/search/");
    assert.ok(await page.locator("[data-rp-item]:visible").count()>=8);
    await noJs.close();
    assert.deepEqual(failures,[]);
    console.log("Browser checks passed: 3 viewports, 4 experiments, CSV downloads, search and no-JavaScript content.");
  } finally {await browser.close();}
}
main().catch(error=>{console.error(error);process.exitCode=1;});
