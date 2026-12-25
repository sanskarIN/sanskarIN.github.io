"use strict";
const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const fs = require("node:fs/promises");
const base = process.env.RESEARCH_URL || "http://127.0.0.1:8765";
const portal = require("../../../_data/research_portal.json");

const handbookSections = [
  ["compare", "Choose a dataset"],
  ["cpptitan-handbook", "CppTitan handbook"],
  ["scarp-handbook", "Scarp AI Data handbook"],
  ["review-checklist", "Review checklist"],
  ["cpp-casebook-title", "CppTitan review casebook"],
  ["scarp-casebook-title", "Scarp replay casebook"],
  ["admission-title", "From candidate to admitted material"],
  ["evaluation-title", "Plan an independent evaluation"],
  ["receipts-title", "Document a reproducible review receipt"],
];

async function checkHandbook(page, width) {
  const toc = page.getByRole("navigation", {name:"On this page"});
  const links = toc.getByRole("link");
  assert.deepEqual(await links.allTextContents(), handbookSections.map(([, title]) => title));
  for (const [id, title] of handbookSections) {
    assert.equal(await toc.getByRole("link", {name:title,exact:true}).getAttribute("href"), "#" + id, title);
    const heading = page.locator("h2#" + id);
    assert.equal(await heading.count(), 1, id);
    assert.equal((await heading.innerText()).trim(), title, id);
    assert.ok(await heading.isVisible(), id);
  }
  const canonical = await page.locator('link[rel="canonical"]').getAttribute("href");
  assert.equal(new URL(canonical, base).pathname, "/dataset/");
  const measure = await page.evaluate(() => ({
    actual:document.documentElement.scrollWidth, viewport:document.documentElement.clientWidth
  }));
  assert.ok(measure.actual <= measure.viewport + 2,
    "Dataset handbook overflow at " + width + ": " + JSON.stringify(measure));
}

async function main() {
  const browser = await chromium.launch({headless: true});
  const failures = [];
  try {
    const phoneContext = await browser.newContext({
      viewport:{width:320,height:900}, javaScriptEnabled:false, reducedMotion:"reduce"
    });
    try {
      const phonePage = await phoneContext.newPage();
      assert.equal((await phonePage.goto(base + "/dataset/")).status(), 200);
      await checkHandbook(phonePage, 320);
      assert.equal(await phonePage.getByRole("heading",{level:1,name:"Datasets"}).count(), 1);
      assert.equal((await phonePage.request.get(base + "/research/datasets/")).status(), 200);
    } finally { await phoneContext.close(); }
    for (const width of [375, 768, 1440]) {
      const context = await browser.newContext({viewport:{width,height:900},acceptDownloads:true,reducedMotion:"reduce"});
      const page = await context.newPage();
      page.on("pageerror", error => failures.push(error.message));
      for (const path of ["/research/","/research/projects/primedynamics/","/research/projects/complexitydynamics/","/research/projects/axiom-mind/","/research/search/"]) {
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
      const datasetsLanding = await page.goto(base + "/dataset/");
      assert.equal(datasetsLanding.status(), 200);
      await checkHandbook(page, width);
      if (width === 375) {
        const scarpJump = page.getByRole("navigation", {name:"On this page"})
          .getByRole("link", {name:"Scarp AI Data handbook", exact:true});
        await scarpJump.focus();
        await page.keyboard.press("Enter");
        await page.waitForURL("**/dataset/#scarp-handbook");
        assert.equal(new URL(page.url()).hash, "#scarp-handbook");
      }
      assert.equal(await page.getByRole("heading", {level:1,name:"Datasets"}).count(), 1);
      const datasetDirectory = page.getByRole("region", {name:"Featured datasets"});
      for (const [slug,title,hub] of [
        ["cpptitan","CppTitan","https://huggingface.co/datasets/sanskarIN/CppTitan"],
        ["scarp-ai-data","Scarp AI Data","https://huggingface.co/datasets/ScarpLang/scarp-ai-data"],
      ]) {
        assert.equal(await datasetDirectory.getByRole("link", {name:"Read the " + title + " guide"}).getAttribute("href"), "/research/datasets/" + slug + "/");
        assert.equal(await datasetDirectory.getByRole("link", {name:"Browse " + title + " on Hugging Face"}).getAttribute("href"), hub);
      }
      assert.equal(await page.getByRole("link", {name:"Explore the research dataset catalog"}).getAttribute("href"), "/research/datasets/");
      assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth + 2), "Datasets landing overflows at " + width);
      await page.goto(base + "/research/datasets/");
      for (const [slug, title, excerpt, artifact] of [
        ["cpptitan", "CppTitan", "clamp_to_zero", "https://huggingface.co/datasets/sanskarIN/CppTitan"],
        ["scarp-ai-data", "Scarp AI Data", "bind count", "https://huggingface.co/datasets/ScarpLang/scarp-ai-data"],
      ]) {
        const catalog = page.locator("[data-rp-catalog]");
        const entry = catalog.getByRole("link", {name:title,exact:true});
        assert.equal(await entry.getAttribute("href"), "/research/datasets/" + slug + "/");
        await entry.focus();
        await page.keyboard.press("Enter");
        await page.waitForURL("**/research/datasets/" + slug + "/");
        assert.equal(await page.getByRole("navigation", {name:"Research breadcrumb"}).getByRole("link", {name:"Research Datasets"}).getAttribute("href"), "/research/datasets/");
        assert.equal(await page.getByRole("link", {name:"View dataset: " + title}).getAttribute("href"), artifact);
        assert.ok((await page.locator("#dataset-example + p").innerText()).trim().length > 0);
        assert.ok((await page.locator("#dataset-example ~ pre code").innerText()).includes(excerpt));
        assert.equal(await page.locator("#dataset-admission").count(), 1);
        const fits = await page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth + 2);
        assert.ok(fits, "Dataset page overflow: " + slug + " at " + width);
        await page.goto(base + "/research/datasets/");
      }
      for (const [slug, status, methodText, resource] of [
        ["primedynamics", "Active", "reproducible experiments", "/research/lab/prime-gap-demo/"],
        ["axiom-mind", "Exploratory", "counterexamples", "/research/formal-verification/"],
      ]) {
        const route = "/research/projects/" + slug + "/";
        await page.goto(base + route);
        const jumps = page.getByRole("navigation", {name:"Project quick links"});
        assert.deepEqual(await jumps.getByRole("link").allTextContents(), ["Overview", "Status and evidence", "Resources"]);
        assert.equal(await page.getByRole("navigation", {name:"Research sections"}).count(), 0);
        assert.equal(await page.locator("#project-overview h2").innerText(), "At a glance");
        assert.match(await page.locator("#project-overview").innerText(), new RegExp(methodText));
        assert.match(await page.locator("#project-evidence").innerText(), new RegExp("Project status: " + status));
        const resources = page.locator("#project-resources");
        assert.equal(await resources.getByRole("link", {name:"Back to Research"}).getAttribute("href"), "/research/");
        assert.equal(await resources.getByRole("link", {name:"search the research catalog"}).getAttribute("href"), "/research/search/");
        assert.equal(await resources.locator('a[href="' + resource + '"]').count(), 1);
        assert.equal(await page.getByRole("link", {name:"Subscribe to project updates (Atom)"}).getAttribute("href"), route + "feed.xml");
        assert.equal((await page.request.get(base + resource)).status(), 200);
        assert.ok(await page.locator("#section-1").count(), "legacy section anchor retained");
        if (slug === "axiom-mind") {
          assert.equal(await page.getByRole("heading", {name:"Related research records"}).count(),0);
        } else {
          assert.equal(await page.locator("#eq-primorial").count(),1);
          assert.equal(await page.locator("#phase-phase-1").count(),1);
          assert.equal(await page.getByRole("heading",{name:"Related research records"}).count(),1);
        }
        await jumps.getByRole("link", {name:"Status and evidence"}).focus();
        await page.keyboard.press("Enter");
        await page.waitForURL("**/#project-evidence");
      }
      await page.goto(base + "/research/projects/complexitydynamics/");
      assert.equal(await page.getByRole("navigation", {name:"Project quick links"}).count(), 0);
      assert.equal(await page.getByRole("navigation", {name:"Research sections"}).count(), 1);
      await page.goto(base+"/research/");
      const quickLinks = page.getByRole("navigation", {name:"Research quick links"});
      assert.deepEqual(await quickLinks.getByRole("link").allTextContents(), ["Projects","Publications","Search research"]);
      const projects = page.locator("#research-projects");
      const projectLinks = projects.locator("h3 a");
      const publicProjects = portal.records.filter(item => item.kind === "project" && item.visibility === "public");
      assert.equal(await projectLinks.count(), publicProjects.length);
      for (const project of publicProjects) {
        assert.equal(await projects.getByRole("link", {name:project.title, exact:true}).getAttribute("href"), project.url);
      }
      assert.equal(await projects.getByRole("link", {name:"Axiom Mind"}).count(), 1);
      assert.equal(await page.getByRole("navigation", {name:"Research sections"}).count(), 0);
      await quickLinks.getByRole("link", {name:"Projects"}).focus();
      await page.keyboard.press("Enter");
      assert.equal(new URL(page.url()).hash, "#research-projects");
      const publications = page.locator("#research-publications");
      const archive = publications.locator("#archive-results");
      assert.equal(await publications.getByRole("link", {name:"Follow updates (Atom)"}).getAttribute("href"), "/research/feed.xml");
      assert.match(await publications.locator(":scope > .note").innerText(), /[0-9]+ published research posts? · [0-9]+ downloadable resources?/);
      const archiveFilter = publications.locator("[data-archive-filter]");
      await archiveFilter.waitFor({state:"visible"});
      const originalCount = await archive.locator("[data-archive-item]:visible").count();
      assert.ok(originalCount > 0);
      await archiveFilter.locator("[data-archive-q]").fill("unlikely-nonexistent-publication");
      await archive.locator("[data-archive-empty]").waitFor({state:"visible"});
      assert.equal(await archive.locator("[data-archive-item]:visible").count(),0);
      assert.equal(new URL(page.url()).searchParams.get("archive-q"),"unlikely-nonexistent-publication");
      await archiveFilter.locator("[data-archive-reset]").click();
      await archive.locator("[data-archive-empty]").waitFor({state:"hidden"});
      assert.equal(await archive.locator("[data-archive-item]:visible").count(), originalCount);
      assert.equal(new URL(page.url()).searchParams.has("archive-q"), false);
      const explore = page.locator("#research-explore");
      for (const target of portal.sections.filter(item => !["projects","publications","search"].includes(item.id))) {
        assert.equal(await explore.locator(`a[href="${target.url}"]`).count(), 1, target.url);
      }
      for (const category of portal.categories) {
        assert.equal(await explore.locator(`a[href="${category.url}"]`).count(), 1, category.url);
      }
      const summary = explore.locator("summary").first();
      await summary.focus();
      await page.keyboard.press("Enter");
      assert.ok(await explore.locator("details[open]").count());
      await explore.getByRole("link", {name:"Research Notes", exact:true}).waitFor({state:"visible"});
      await page.keyboard.press("Space");
      assert.equal(await explore.locator("details[open]").count(), 0);

      await page.goto(base+"/research/search/?project=axiom-mind&q=generalization");
      await page.locator("[data-rp-filters]").waitFor({state:"visible"});
      assert.equal(await page.locator("[data-rp-item]:visible").count(), 1);
      await page.locator("[data-rp-item]:visible").getByRole("link", {name:"Axiom Mind"}).waitFor({state:"visible"});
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
    await page.goto(base+"/research/");
    await page.locator("#research-projects").getByRole("link",{name:"Axiom Mind"}).waitFor({state:"visible"});
    const fallbackExplore = page.locator("#research-explore");
    await fallbackExplore.locator("summary").first().focus();
    await page.keyboard.press("Enter");
    await fallbackExplore.getByRole("link",{name:"Research Notes",exact:true}).waitFor({state:"visible"});
    await page.goto(base+"/research/projects/primedynamics/");
    assert.ok(await page.locator("math").count()>=2);
    await page.goto(base+"/research/search/");
    assert.ok(await page.locator("[data-rp-item]:visible").count()>=8);
    await noJs.close();
    assert.deepEqual(failures,[]);
    console.log("Browser checks passed: 3 viewports, 4 experiments, CSV downloads, landing navigation, publication filtering, Axiom Mind search and no-JavaScript content.");
  } finally {await browser.close();}
}
main().catch(error=>{console.error(error);process.exitCode=1;});
