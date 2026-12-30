import assert from "node:assert/strict";import fs from "node:fs";import {chromium} from "playwright";
const capture=JSON.parse(fs.readFileSync(process.argv[2],"utf8")),url=process.argv[3];
const fmt=rows=>Object.keys(rows).length?Object.entries(rows).sort((a,b)=>Number(a[0])-Number(b[0])).map(([k,v])=>k+": "+(v>0?"+":"")+v).join("\n"):"∅ (empty)";
const browser=await chromium.launch({headless:true});
try {for(const viewport of [{width:1280,height:720},{width:375,height:812}]){
  const page=await browser.newPage({viewport});const errors=[];page.on("pageerror",e=>errors.push(String(e)));
  await page.goto(url);await page.locator("#scenario option").first().waitFor({state:"attached"});
  assert.equal(await page.locator("#source").innerText(),"Native source "+capture.source.slice(0,12)+" · "+capture.scenarios.reduce((n,s)=>n+s.modes.weighted.length+s.modes.distinct.length,0)+" verified steps");
  assert.deepEqual(await page.locator('#scenario option').evaluateAll(os=>os.map(o=>o.value)),capture.scenarios.map(s=>s.id));
  for(const s of capture.scenarios){await page.locator("#scenario").selectOption(s.id);
    for(const mode of ["weighted","distinct"]){await page.locator("#mode").selectOption(mode);
    for(const row of s.modes[mode]){await page.getByRole("button",{name:"Step "+row.step,exact:true}).click();
      const batch=s.batches[row.step-1];
      assert.equal(await page.locator("#left").textContent(),`key ${batch[0]} · value ${batch[1]} · weight ${batch[2]}`);
      assert.equal(await page.locator("#right").textContent(),`key ${batch[3]} · value ${batch[4]} · weight ${batch[5]}`);
      for(const k of ["join_delta","join_snapshot","group_delta","group_snapshot"])assert.equal(await page.locator("#"+k).textContent(),fmt(row[k]));
      assert.equal(await page.getByRole("button",{name:"Step "+row.step,exact:true}).getAttribute("aria-pressed"),"true");
      assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
      assert.equal(await page.locator("#mode-explanation").textContent()!== "",true);
    }
    } }
  // Changing calculation preserves the selected step instead of resetting the journey.
  await page.locator("#scenario").selectOption("distinct-crossings");
  await page.locator("#mode").selectOption("weighted");
  await page.getByRole("button",{name:"Step 2",exact:true}).click();
  const weighted=capture.scenarios.find(s=>s.id==="distinct-crossings").modes.weighted[1];
  const distinct=capture.scenarios.find(s=>s.id==="distinct-crossings").modes.distinct[1];
  assert.equal(await page.locator("#group_delta").textContent(),fmt(weighted.group_delta));
  await page.locator("#mode").selectOption("distinct");
  assert.equal(await page.getByRole("button",{name:"Step 2",exact:true}).getAttribute("aria-pressed"),"true");
  assert.equal(await page.locator("#group_delta").textContent(),fmt(distinct.group_delta));
  assert.deepEqual(errors,[]);await page.close();
  const unavailable=await browser.newPage({viewport});
  await unavailable.route("**/capture.json",route=>route.fulfill({status:503,body:"unavailable"}));
  await unavailable.goto(url);
  await unavailable.getByText("Verified receipt unavailable. Refresh to retry.",{exact:true}).waitFor({state:"visible"});
  assert.equal(await unavailable.locator("#scenario").isDisabled(),true);
  assert.equal(await unavailable.locator("#mode").isDisabled(),true);
  assert.equal(await unavailable.locator("#steps button").count(),0);
  await unavailable.close();
}}finally{await browser.close();}
console.log("Native Frege receipt: "+(2*capture.scenarios.reduce((n,s)=>n+s.modes.weighted.length+s.modes.distinct.length,0))+" viewport/mode/step checks passed, plus retained step controls");
