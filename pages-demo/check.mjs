import assert from "node:assert/strict";
import fs from "node:fs";
import {chromium} from "playwright";
const capture=JSON.parse(fs.readFileSync(process.argv[2],"utf8")),url=process.argv[3];
const fmt=rows=>Object.keys(rows).length?Object.entries(rows).sort((a,b)=>Number(a[0])-Number(b[0])).map(([k,v])=>k+": "+(v>0?"+":"")+v).join("\n"):"∅ (empty)";
const countSteps=data=>data.scenarios.reduce((n,s)=>n+data.moduli.reduce((m,k)=>m+s.moduli[k].weighted.length+s.moduli[k].distinct.length,0),0);
const browser=await chromium.launch({headless:true});
try {for(const viewport of [{width:1280,height:720},{width:375,height:812}]){
  const page=await browser.newPage({viewport});const errors=[];page.on("pageerror",e=>errors.push(String(e)));
  await page.goto(url);await page.locator("#modulus").waitFor({state:"visible"});
  await page.waitForFunction(()=>!document.getElementById("modulus").disabled);
  assert.equal(await page.locator("#source").innerText(),"Native source "+capture.source.slice(0,12)+" · "+countSteps(capture)+" verified steps");
  assert.deepEqual(await page.locator("#modulus option").evaluateAll(os=>os.map(o=>o.value)),capture.moduli.map(String));
  assert.equal(await page.locator("#modulus").inputValue(),"2");
  assert.deepEqual(await page.locator("#scenario option").evaluateAll(os=>os.map(o=>o.value)),capture.scenarios.map(s=>s.id));
  for(const s of capture.scenarios){await page.locator("#scenario").selectOption(s.id);
    for(const modulus of capture.moduli){await page.locator("#modulus").selectOption(String(modulus));
      for(const mode of ["weighted","distinct"]){await page.locator("#mode").selectOption(mode);
        for(const row of s.moduli[modulus][mode]){
          await page.getByRole("button",{name:"Step "+row.step,exact:true}).click();
          const batch=s.batches[row.step-1];
          assert.equal(await page.locator("#left").textContent(),`key ${batch[0]} · value ${batch[1]} · weight ${batch[2]}`);
          assert.equal(await page.locator("#right").textContent(),`key ${batch[3]} · value ${batch[4]} · weight ${batch[5]}`);
          for(const k of ["join_delta","join_snapshot","group_delta","group_snapshot"])assert.equal(await page.locator("#"+k).textContent(),fmt(row[k]));
          assert.equal(await page.getByRole("button",{name:"Step "+row.step,exact:true}).getAttribute("aria-pressed"),"true");
          assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
          assert.match(await page.locator("#mode-explanation").textContent(),new RegExp("modulo "+modulus+"\\."));
        }
      }
    }
  }
  // Change both controls at a retained step; grouping changes but join does not.
  await page.locator("#scenario").selectOption("signed-and-parity");
  await page.locator("#modulus").selectOption("2");
  await page.locator("#mode").selectOption("weighted");
  await page.getByRole("button",{name:"Step 2",exact:true}).click();
  const s=capture.scenarios.find(s=>s.id==="signed-and-parity");
  await page.locator("#modulus").selectOption("7");
  assert.equal(await page.getByRole("button",{name:"Step 2",exact:true}).getAttribute("aria-pressed"),"true");
  assert.equal(await page.locator("#group_snapshot").textContent(),fmt(s.moduli[7].weighted[1].group_snapshot));
  assert.equal(await page.locator("#join_snapshot").textContent(),fmt(s.moduli[2].weighted[1].join_snapshot));
  await page.locator("#mode").selectOption("distinct");
  assert.equal(await page.getByRole("button",{name:"Step 2",exact:true}).getAttribute("aria-pressed"),"true");
  assert.equal(await page.locator("#group_delta").textContent(),fmt(s.moduli[7].distinct[1].group_delta));
  assert.deepEqual(errors,[]);await page.close();
  for(const body of [null,JSON.stringify({...capture,moduli:[2,3]})]){
    const unavailable=await browser.newPage({viewport});
    await unavailable.route("**/capture.json",route=>route.fulfill(body===null?{status:503,body:"unavailable"}:{status:200,contentType:"application/json",body}));
    await unavailable.goto(url);
    await unavailable.getByText("Verified receipt unavailable. Refresh to retry.",{exact:true}).waitFor({state:"visible"});
    for(const id of ["scenario","mode","modulus"])assert.equal(await unavailable.locator("#"+id).isDisabled(),true);
    assert.equal(await unavailable.locator("#steps button").count(),0);
    await unavailable.close();
  }
}}finally{await browser.close();}
console.log("Native Frege receipt: "+(2*countSteps(capture))+" viewport/mode/modulus/step checks passed, plus retained step controls");
