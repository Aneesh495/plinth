import assert from "node:assert/strict";import fs from "node:fs";import {chromium} from "playwright";
const capture=JSON.parse(fs.readFileSync(process.argv[2],"utf8")),url=process.argv[3];
const fmt=rows=>Object.keys(rows).length?Object.entries(rows).sort((a,b)=>Number(a[0])-Number(b[0])).map(([k,v])=>k+": "+(v>0?"+":"")+v).join("\n"):"∅ (empty)";
const browser=await chromium.launch({headless:true});
try {for(const viewport of [{width:1280,height:720},{width:375,height:812}]){
  const page=await browser.newPage({viewport});const errors=[];page.on("pageerror",e=>errors.push(String(e)));
  await page.goto(url);await page.locator("#scenario option").first().waitFor({state:"attached"});
  assert.equal(await page.locator("#source").innerText(),"Native source "+capture.source.slice(0,12)+" · 12 verified steps");
  assert.deepEqual(await page.locator('#scenario option').evaluateAll(os=>os.map(o=>o.value)),capture.scenarios.map(s=>s.id));
  for(const s of capture.scenarios){await page.locator("#scenario").selectOption(s.id);
    for(const row of s.steps){await page.getByRole("button",{name:"Step "+row.step,exact:true}).click();
      const batch=s.batches[row.step-1];
      assert.equal(await page.locator("#left").textContent(),`key ${batch[0]} · value ${batch[1]} · weight ${batch[2]}`);
      assert.equal(await page.locator("#right").textContent(),`key ${batch[3]} · value ${batch[4]} · weight ${batch[5]}`);
      for(const k of ["join_delta","join_snapshot","group_delta","group_snapshot"])assert.equal(await page.locator("#"+k).textContent(),fmt(row[k]));
      assert.equal(await page.getByRole("button",{name:"Step "+row.step,exact:true}).getAttribute("aria-pressed"),"true");
      assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
    }}
  assert.deepEqual(errors,[]);await page.close();
}}finally{await browser.close();}
console.log("Native Frege receipt: 24 viewport/step checks passed");
