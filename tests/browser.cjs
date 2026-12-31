const {chromium} = require('playwright');
const axe = require('axe-core');
const path = require('node:path');
const fs = require('node:fs');
const {pathToFileURL} = require('node:url');
const assert = require('node:assert/strict');
const catalog = require('../docs/catalog.json');
const {records,comparisons}=catalog;
const {projects:entries}=require('../docs/index.json');
const fw=require('../docs/fieldwork.json');
const bySlug=new Map(records.map(r=>[r.slug,r]));
const local = f=>pathToFileURL(path.resolve(__dirname,'../docs',f)).href;

async function checkLive(browser,errors) {
  // Only test against intercepted responses. No publisher request leaves the browser.
  const page=await browser.newPage({viewport:{width:390,height:844}});
  await page.clock.setFixedTime(new Date('2027-01-03T08:30:00Z'));
  page.setDefaultTimeout(5000);
  page.on('pageerror',e=>errors.push(String(e)));
  const requests=[];
  let html;
  await page.route('https://**/*',async route=>{
    const req=route.request();
    requests.push([req.url(),req.headers().referer,req.headers().cookie]);
    if(!html)return route.abort();
    await route.fulfill({contentType:'text/html',headers:{'access-control-allow-origin':'*'},body:html});
  });
  const source='https://www.vals.ai/benchmarks/';
  function fixture(title,method,rows,terminal){
    const metric=terminal?'<th>Harness</th><th>Score</th>':'<th>Accuracy</th>';
    return '<h1>'+title+'</h1><p>Updated 1/2/2027</p><p>'+method+'</p>'+
      '<h2 id="benchmark-leaderboard-title">'+title+' leaderboard</h2>'+
      '<table aria-labelledby="benchmark-leaderboard-title"><thead><tr><th>Rank</th><th>Model</th>'+metric+'</tr></thead><tbody>'+
      rows.map(([name,score],i)=>'<tr><td>'+(i+1)+'</td><th>'+name+'</th>'+
        (terminal?'<td>Mini-SWE-agent</td>':'')+'<td>'+score+'</td></tr>').join('')+
      '</tbody></table><img src="https://invalid.example/image"><script>document.title="injected"</script>';
  }
  const terminalMethod='70 tasks from upstream v0.1.0 with pass@1 from a single run per model';
  const sample=fixture('Terminal-Bench-Science',terminalMethod,
    [['Example A','83.00%'],['Example B','83.00%'],['Example C','78.50%'],['Example D','78.50%'],['Example E','60.00%']],true);
  const click=async(key,body,path)=>{
    html=body;
    const count=requests.length;
    const panel=page.locator('.live[data-board="'+key+'"]');
    await panel.locator('button').click();
    await panel.locator('a').waitFor();
    assert.deepEqual(requests.slice(count),[[source+path,undefined,undefined]]);
    assert.equal(await panel.locator('a').getAttribute('href'),source+path);
    return panel;
  };
  await page.goto(local('frontier.html')+'?q=private+lookup');
  assert.equal(requests.length,0);
  const saved=await page.innerText('#independent>.report');
  // The graph tracks fixed model names, including rows outside the top three.
  const graph=page.locator('.graph-switch figure:visible');
  const gap=page.locator('#model-gap strong');
  assert.equal(await graph.locator('tbody tr').count(),8);
  assert.equal(await graph.locator('tbody .open-model').count(),2);
  assert.equal(await gap.innerText(),'1.12 percentage points higher');
  assert(await graph.locator('.ticks').evaluate(e=>e.clientHeight<30));
  await page.click('#lab-score summary');
  for(const value of ['-1','101','0.001']) {
    await page.fill('#lab-input',value);
    assert(await graph.locator('tfoot').isHidden());
    assert.match(await page.innerText('#lab-message'),/0 to 100/);
  }
  for(const value of ['0','100','42.93']) {
    await page.fill('#lab-input',value);
    assert.equal(await graph.locator('tfoot .value').innerText(),Number(value).toFixed(2)+'%');
  }
  await page.click('[for=plot-terminal-science]');
  assert.equal(await gap.innerText(),'37.14 percentage points lower');
  assert.match(await page.innerText('#model-gap'),/Kimi K3.1 Pro passed 24 of 70 tasks/);
  assert(await page.isVisible('#lab-score a[href="test.html#tbs"]'));
  assert(await page.isHidden('#lab-score a[href="test.html#mystery"]'));
  assert.equal(await page.inputValue('#lab-input'),'');
  assert(await graph.locator('tfoot').isHidden());
  await page.selectOption('#weight-choice','DeepSeek V4.1 Flash');
  await page.selectOption('#reference-choice','GPT-6.3 Astra');
  assert.equal(await gap.innerText(),'80.00 percentage points lower');
  assert.match(await page.innerText('#model-gap'),/DeepSeek V4.1 Flash passed 1 of 70 tasks/);
  await page.fill('#lab-input','42.93');
  assert.match(await page.innerText('#lab-message'),/whole number of passes/);
  await page.fill('#lab-input','42.86');
  assert.match(await page.innerText('#lab-message'),/38.57 percentage points lower than GPT-6.3 Astra/);
  assert(!page.url().includes('42.86'));
  assert.equal(requests.length,0);
  const scores=fw.frontier.find(t=>t.id==='terminal-science').reports.find(r=>r.publisher==='Vals AI').rows;
  const changed=fixture('Terminal-Bench-Science',terminalMethod,
    scores.map(([name,score])=>[name,name==='DeepSeek V4.1 Flash'?'2.86%':score+'%']),true);
  const checkGraph=async(body)=>{
    html=body;
    const count=requests.length;
    await graph.locator('.check-chart').click();
    await graph.locator('.check-chart:enabled').waitFor();
    assert.deepEqual(requests.slice(count),[[source+'terminal-bench-science',undefined,undefined]]);
    assert.equal(await page.innerText('#independent>.report'),saved);
    assert.equal(await graph.locator('tfoot .value').innerText(),'42.86%');
  };
  await checkGraph(changed);
  assert.equal(await gap.innerText(),'78.57 percentage points lower');
  assert.equal(await graph.locator('tbody tr:last-child .track span').evaluate(e=>e.style.width),'2.86%');
  assert.match(await graph.locator('.source-date').innerText(),/Live board 2 Jan 2027/);
  await graph.locator('.restore-chart').click();
  assert.equal(await gap.innerText(),'80.00 percentage points lower');
  await checkGraph(changed.replace('2.86%','1.43%'));
  assert.match(await graph.locator('.plot-status').innerText(),/All 8 scores match/);
  for(const broken of [changed.replace('Kimi K3.1 Pro','Kimi K3'),changed.replace('Mini-SWE-agent','Other'),
    changed.replace('pass@1','pass@3'),null]){
    await checkGraph(broken);
    assert.match(await graph.locator('.plot-status').innerText(),/Could not verify/);
    assert.equal(await gap.innerText(),'80.00 percentage points lower');
    assert(await graph.locator('.restore-chart').isHidden());
  }
  await page.click('#clear-lab');
  assert(await graph.locator('tfoot').isHidden());
  await page.click('[for=plot-investigation]');
  assert.equal(await page.inputValue('#lab-input'),'42.93');
  await page.click('[for=plot-science]');
  assert.equal(await page.inputValue('#lab-input'),'');
  assert.equal(await gap.innerText(),'43.70 percentage points lower');
  assert(!page.url().includes('42.93'));
  const run=body=>click('terminal-science',body,'terminal-bench-science');
  const panel=await run(sample);
  assert.notEqual(await page.title(),'injected');
  assert.equal(await panel.locator('.rank').count(),2);
  assert.equal(await panel.locator('tbody tr:visible').count(),4);
  assert.match(await panel.locator('.live-status').innerText(),/2 Jan 2027.*3 Jan 2027/);
  assert.equal(await page.locator('.frontier .stale[hidden]').count(),fw.frontier.length);
  for(const broken of [null,'<p>unavailable</p>',sample.replace('1/2/2027','1/2/2025'),sample.replace('1/2/2027','3/5/2099'),
    sample.replace('0.1.0','0.2.0'),sample.replace('Mini-SWE-agent','different software'),sample.replace('83.00','101'),
    sample.replace('83.00','21.00'),sample.replace('Score','Cost'),sample.replace('Example A','Example B')]){
    await run(broken);
    assert.match(await panel.innerText(),/Could not verify/);
    assert.equal(await panel.locator('table').count(),0);
    assert.equal(await page.innerText('#independent>.report'),saved);
  }
  await page.goto(local('results.html')+'?q=private+lookup');
  for(const [key,path,title,method] of [
    ['science','science_index','Vals Science Index','even weighting of three benchmarks BioMysteryBench, MysteryMechanism, and Terminal-Bench-Science'],
    ['investigation','biomysterybench','BioMysteryBench','Terminus 2 agent harness, mean of three independent full-benchmark runs, openai/gpt-5.6-terra']]){
    const rows=fw.boards.find(b=>b.id===key).rows.slice(0,3).map(r=>[r[0],r.at(-1)]);
    const board=await click(key,fixture(title,method,rows,false),path);
    assert.match(await board.innerText(),/match the saved table/);
    await board.locator('summary').click();
    assert.equal(await board.locator('tbody tr:visible').count(),3);
  }
  await page.close();
}

(async()=>{
 const browser=await chromium.launch();
 try {
  const page=await browser.newPage({viewport:{width:1366,height:930},acceptDownloads:true});
  page.setDefaultTimeout(4500);
  const errors=[];
  page.on('pageerror',e=>errors.push(String(e)));
  page.on('request',req=>{if(/^https?:/.test(req.url())) errors.push('Network request on page load '+req.url())});
  const visible=page.locator('#rows li:visible');
  // A method developer can check eligibility without first finding a special view.
  for (const width of [1366,390]) {
    await page.setViewportSize({width,height:width===390?844:930});
    await page.goto(local('index.html'));
    assert.match(await page.innerText('.hero'),new RegExp(entries.length+' entries across '+new Set(entries.map(r=>r.domain)).size+' fields'));
    assert.equal(await page.locator('.hero img').count(),0);
    for (const href of ['results.html','test.html','frontier.html']) {
      const box=await page.locator('.hero a[href="'+href+'"]').boundingBox();
      assert(box&&box.y+box.height<page.viewportSize().height,href);
    }
    const first=await page.locator('#rows .task').first().boundingBox();
    assert(first.y+first.height<page.viewportSize().height,'The opening screen must include a biological task');
    assert(await page.locator('#learn').evaluate(l=>!!(document.querySelector('#catalogue').compareDocumentPosition(l)&Node.DOCUMENT_POSITION_FOLLOWING)));
    await page.selectOption('[name=domain]','Single-cell biology');
    assert.match(await page.innerText('#item-open-problems'),/Method or server · Public/);
    assert.match(await page.innerText('#item-scbench-long'),/Analysis agent · Public/);
    assert.match(await page.innerText('#item-scib'),/No route listed/);
    await page.selectOption('[name=tool]','Method or server');
    assert.match(await page.innerText('#tip'),/documented testing routes only/);
    assert(await page.isVisible('#item-open-problems'));
    assert(!await page.isVisible('#item-scbench-long'));
    const summary=page.locator('#item-open-problems .meaning summary');
    await summary.press('Enter');
    assert((await page.innerText('#item-open-problems')).includes(bySlug.get('open-problems').limit));
    assert((await page.innerText('#item-open-problems')).includes(fw.boards.find(b=>b.id==='single-cell').takeaway));
    await page.click('#item-open-problems .test-option a');
    await page.locator('#open-problems .testbody').waitFor();
    assert.match(await page.getAttribute('#open-problems .sources a','href'),/tree\/v2\.0\.0$/);
    assert.match(await page.innerText('#open-problems'),/v3\.0\.0/);
    await page.goto(local('index.html'));
    for (const [name,id,key] of [['Geneformer','open-problems','single-cell'],['GEMME','proteingym','proteins']]){
      await page.fill('[name=q]',name);
      const target='results.html?q='+name+'#'+key;
      assert.equal(await page.getAttribute('#item-'+id+' .record-name','href'),target);
      assert.equal(await page.getAttribute('#item-'+id+' .paths-cell a','href'),target);
      await page.click('#item-'+id+' .record-name');
      assert(await page.isVisible('#'+key+' .match:visible'));
      await page.goBack();
      assert.equal(await page.inputValue('[name=q]'),name);
      await page.click('#reset');
      assert.equal(await page.getAttribute('#item-'+id+' .paths-cell a','href'),'results.html#'+key);
    }
    await page.fill('[name=q]','Gemini 4 Neon');
    await page.click('#lookup-tip a');
    await page.locator('#lookup').waitFor();
    assert.equal(await page.inputValue('#lookup input'),'Gemini 4 Neon');
    assert.equal(await page.locator('#matching-boards a').count(),2);
    assert(await page.isVisible('#matching-reports a[href$="#model-chart"]'));
    await page.fill('#lookup input','Gemini Helium');
    assert.match(await page.innerText('#matches'),/No match in the selected rows/);
    assert(await page.isVisible('#matching-reports a[href$="#terminal-science"]'));
    assert(await page.isVisible('#sources a[href="#providers"]'));
    assert.equal(await page.locator('#sources a[href^="https:"]:visible').count(),fw.boards.length+1);
    await page.fill('#lookup input','Geneformer');
    await page.click('#matching-boards a[href="#single-cell"]');
    assert.equal(await page.innerText('#single-cell .numbers .match th'),'Geneformer');
    assert.deepEqual(await page.locator('#single-cell .match td').allTextContents(),['Missing','Missing']);
    assert.equal(await page.locator('#single-cell .match th').evaluate(el=>getComputedStyle(el).textDecorationLine),'none');
    assert.match(await page.getAttribute('#single-cell .numbers a','href'),/label_projection\/v2\.0\.0\/$/);
    assert(await page.isVisible('#single-cell a[href="benchmarks/open-problems.html"]'));
    assert.match(await page.innerText('#single-cell .numbers'),/Missing results/);
    await page.reload();
    assert.equal(await page.locator('tr.match').count(),1);
    await page.fill('#lookup input','GPT 6.3');
    const grouped=fw.boards.filter(b=>b.rows.some(r=>r[0].includes('GPT-6.3')));
    assert.deepEqual(await page.locator('#matching-boards a').evaluateAll(as=>as.map(a=>a.hash)),grouped.map(b=>'#'+b.id));
    assert.equal(await page.locator('.board .numbers tbody tr:visible').count(),fw.boards.reduce((n,b)=>n+b.rows.length,0));
    await page.fill('#lookup input','GEMME');
    assert.equal(await page.locator('#matching-boards a').count(),1);
    for(const mode of [1,2]){
      await page.click('#proteins [for=mode'+mode+']');
      assert.equal(await page.innerText('#proteins .match:visible b:first-child'),'GEMME');
    }
    await page.click('#clear-lookup');
    assert.equal(await page.locator('.match').count(),0);
    assert.equal(await page.inputValue('#lookup input'),'');
    assert(await page.isVisible('#all-comparisons'));
    await page.goto(local('test.html'));
    assert((await page.locator('.testitem summary b').first().boundingBox()).y<page.viewportSize().height);
  }
  await page.setViewportSize({width:1366,height:930});
  await page.goto(local('index.html'));
  assert.equal(await visible.count(),entries.length);
  await page.keyboard.press('/');
  assert.equal(await page.evaluate(()=>document.activeElement.name),'q');
  await page.keyboard.type('enzyme stability');
  assert.equal(await visible.count(),1);
  assert.match(await visible.first().innerText(),/ProteinGym/);
  await visible.first().locator('.record-name').click();
  await page.click('[for=mode2]');
  assert.match(await page.innerText('.mode2'),/0\.441/);
  await page.keyboard.press('ArrowLeft');
  assert(await page.isVisible('.mode1'));
  await page.click('#back');
  assert.equal(await visible.count(),1);
  await page.fill('input[name=q]','no result xyzzy');
  assert(await page.isVisible('#empty'));assert(await page.isDisabled('#export'));
  await page.click('#empty-reset');
  await page.fill('input[name=q]','2014');
  assert.match(await page.innerText('#rows'),/SEQC/);
  assert.equal(await visible.count(),1);
  await page.click('#reset');
  assert.equal(await visible.count(),entries.length);
  await page.fill('input[name=q]','10.1038/s41592-019-0425-8');
  assert.equal(await visible.count(),1);
  await page.click('#reset');
  await page.click('button[aria-controls="advanced"]');
  assert.equal(await page.getAttribute('.more','aria-expanded'),'true');
  await page.click('[data-lens=guides]');
  assert.equal(await visible.count(),entries.filter(r=>r.formats.includes('Guide')).length);
  await page.click('.more');
  assert.match(await page.innerText('#tip'),/Worked guides/);
  await page.click('.more');
  await page.selectOption('[name=domain]','Single-cell biology');
  assert.equal(await visible.count(),4);
  await page.selectOption('#sort','az');
  assert.match(await visible.first().innerText(),/CellBench/);
  const download=page.waitForEvent('download');
  await page.click('#export');
  const csv=fs.readFileSync(await (await download).path(),'utf8');
  assert.equal(csv.trim().split('\r\n').length,5);
  assert(!csv.includes('ProteinGym'));
  await page.click('#reset');
  for(const key of ['recent','compare','test','guides','use']){
    await page.click('[data-lens='+key+']');
    const expected=entries.filter(r=>r.lenses.includes(key)).map(r=>'item-'+r.slug);
    assert.deepEqual(await visible.evaluateAll(nodes=>nodes.map(el=>el.id)),expected);
    assert.equal(await page.innerText('[data-lens='+key+'] b'),String(expected.length));
    await page.click('#reset');
  }
  const batch=entries.find(r=>r.lenses.includes('recent')).since;
  if(batch!==catalog.version) assert((await page.innerText('[data-lens=recent]')).includes('v'+batch));
  await page.selectOption('[name=tool]','Reference');
  assert.deepEqual(await visible.evaluateAll(nodes=>nodes.map(el=>el.id)),
    entries.filter(p=>p.tools.includes('Reference')).map(p=>'item-'+p.slug));
  await page.click('#reset');
  // A title must resolve to the same destination as the selected action.
  await page.click('[data-lens=compare]');
  const checkResults=async()=>assert.deepEqual(await visible.evaluateAll(nodes=>nodes.filter(el=>
    el.querySelector('.record-name').href!==el.querySelector('.paths-cell a').href).map(el=>el.id)),[]);
  await checkResults();
  for(const project of entries.filter(p=>p.result_url?.startsWith('https://') && ['Board','Study'].includes(p.result_kind))){
    const link=page.locator('#item-'+project.slug+' .record-name');
    assert(await link.isVisible(),project.name+' missing from results');
    assert.equal(await link.getAttribute('href'),project.result_url);
  }
  await page.click('#reset');
  for(const kind of ['Snapshot','Provider','Board','Study','Worked table']){
    await page.selectOption('[name=result_kind]',kind);
    await checkResults();
  }
  await page.selectOption('[name=result_kind]','Snapshot');
  await page.click('#item-mystery .record-name');
  assert(page.url().endsWith('results.html#investigation'));
  assert.match(await page.innerText('#investigation caption'),/Source rows/);
  await page.click('#investigation a[href="test.html#mystery"]');
  await page.locator('#mystery .testbody').waitFor();
  assert(await page.isVisible('#mystery .testbody'));
  await page.click('#mystery a[href$="#mystery-full"]');
  await page.locator('#mystery-full .testbody').waitFor();
  assert(await page.isVisible('#mystery-full .testbody'));
  assert.match(await page.innerText('#mystery-full'),/evaluation only/);
  await page.click('#mystery-full a[href$="#mystery"]');
  await page.locator('#mystery .testbody').waitFor();
  assert(await page.isVisible('#mystery .testbody'));
  await page.goto(local('index.html')+'?view=test&q=BioMysteryBench&gate=Sign-in#catalogue');
  assert.equal(await visible.count(),1);
  assert.equal(await page.getAttribute('#item-mystery .record-name','href'),'test.html#mystery-full');
  await page.selectOption('[name=access]','Subset');
  assert.equal(await visible.count(),0,'The public subset and the gated set have distinct conditions');
  await page.selectOption('[name=gate]','Public');
  assert.equal(await page.getAttribute('#item-mystery .record-name','href'),'test.html#mystery');
  await page.goto(local('index.html'));
  await page.click('[data-lens=test]');
  await page.click('#methods');
  assert.deepEqual(await visible.evaluateAll(nodes=>nodes.map(el=>el.id)),
    entries.filter(p=>p.tools.includes('Method or server')).map(p=>'item-'+p.slug));
  assert.match(await page.innerText('#item-cell-tracking'),/Practice · self-score/);
  assert.match(await page.innerText('#item-cell-tracking'),/Official · submit/);
  await page.click('#reset');
  await page.click('[data-lens=test]');
  await page.fill('input[name=q]','OmicsBench');
  assert.equal(await page.innerText('[data-lens=test] b'),'4');
  assert.equal(await page.innerText('[data-lens=compare] b'),'2');
  await page.click('[data-lens=compare]');
  assert.equal(await visible.count(),2);
  await page.click('[data-lens=""]');
  assert.equal(await visible.count(),4);
  await page.click('#reset');
  await page.click('[data-lens=test]');
  await page.click('#scorable');
  assert.equal(await visible.count(),entries.filter(r=>r.scorable).length);
  assert(!await page.isVisible('#item-scbench-long'));
  assert(await page.isVisible('#item-scbench'));
  assert.equal(await page.locator('#item-cell-tracking .paths-cell a[href^="test"]').count(),2);
  await page.reload();
  assert.equal(await visible.count(),entries.filter(r=>r.scorable).length);
  await page.click('#reset');
  if(!await page.isVisible('[name=gate]'))await page.click('.more');
  await page.selectOption('[name=gate]','Hosted');
  await page.selectOption('[name=access]','Self-score');
  assert(!await page.isVisible('#item-cell-tracking'));
  await page.selectOption('[name=access]','Submit');
  assert.equal(await page.getAttribute('#item-cell-tracking .record-name','href'),'test.html#cell-tracking-official');
  await page.click('#reset');
  await page.selectOption('[name=when]','Assessment');
  if(require('../docs/catalog.json').modified.startsWith('2026'))assert.match(await page.innerText('#rows'),/CAFA4/);
  await page.click('#reset');
  await page.click('[data-lens=use]');
  assert.equal(await visible.count(),entries.filter(r=>r.uptake!=='Uptake unassessed').length);
  await page.click('#reset');
  for(const name of ['uptake','design','stage','when','domain','result_kind','access','gate','tool']){
    const sel=page.locator('select[name='+name+']');
    for(const val of await sel.locator('option').evaluateAll(nodes=>nodes.map(el=>el.value).filter(Boolean))){
      await sel.selectOption(val);
      const expected=entries.filter(r=>{
        if(name==='tool')return r.tools.includes(val);
        if(name==='gate')return r.gates.includes(val);
        if(name==='access')return val==='scorable'?r.scorable:r.access.includes(val);
        if(name!=='when')return r[name]===val;
        return r.editions.map(key=>bySlug.get(key)).some(e=>String(e.report_year)===val||
          (e.event===val&&(!e.report_year||String(e.report_year)===catalog.modified.slice(0,4))));
      });
      assert.equal(await visible.count(),expected.length,name+' = '+val);
    }
    await page.click('#reset');
  }
  // Keep the burst of synthetic searches separate from browser history and reload checks.
  const bulk=await browser.newPage();
  bulk.on('pageerror',err=>errors.push(String(err)));
  bulk.on('request',req=>{if(/^https?:/.test(req.url())) errors.push('Network request in bulk index test '+req.url())});
  await bulk.goto(local('index.html'));
  const misses=await bulk.evaluate(()=>{
    const input=document.querySelector('[name=q]');
    const rows=JSON.parse(document.querySelector('#search-data').textContent);
    const errors=[];
    const projects=JSON.parse(document.querySelector('#directory-data').textContent).projects;
    const [boards,routes]=JSON.parse(document.querySelector('#extras-data').textContent);
    for(const p of projects){
      const row=document.getElementById('item-'+p.slug);
      const queries=[p.identifier,p.name,p.task,...p.member_ids,...p.edam_uris,...p.edam_labels];
      for(const id of p.tests){
        const t=routes[id];
        queries.push(t.name,t.question,...t.links.map(l=>l[1]));
      }
      if(p.board)queries.push(boards[p.board].name,boards[p.board].question,boards[p.board].source);
      for(const q of queries){
        input.value=q;
        input.dispatchEvent(new Event('input',{bubbles:true}));
        if(row.hidden)errors.push([p.slug,q]);
      }
    }
    rows.forEach(r=>{
      const project=projects.find(p=>p.editions.includes(r.slug));
      const row=document.getElementById('item-'+project.slug);
      for(const q of [r.name,r.question,r.identifier,r.edam.uri,r.edam.label,...r.sources.map(s=>s.url),...r.keywords]){
        input.value=q;
        input.dispatchEvent(new Event('input',{bubbles:true}));
        if(row.hidden)errors.push([r.slug,q]);
      }
    });
    return errors;
  });
  await bulk.close();
  assert.deepEqual(misses,[],'Every record should be retrievable by its name, question, tags, IDs and source URLs');
  const find=async (q,first,count)=>{
    await page.fill('input[name=q]',q);
    if(first)assert.match(await visible.first().innerText(),first,q);
    if(count!==undefined)assert.equal(await visible.count(),count,q);
  };
  await find('How do I integrate single cell data?',/scIB/);
  await find('Can I trust an AI agent?',/scBench-Long/);
  await find('AI');
  const aiRows=await visible.evaluateAll(nodes=>nodes.map(el=>el.id));
  for(const p of entries.filter(p=>['Agent evaluation','Model evaluation'].includes(p.stage))){
    assert(aiRows.includes('item-'+p.slug),'AI search missed '+p.name);
  }
  await find('omicsbench reuse',null,4);
  assert.match(await visible.first().innerText(),/Uptake unassessed/);
  await find('topic_3383');
  for(const id of ['vials','ivmicroscopy','cell-tracking'])assert(await page.isVisible('#item-'+id));
  await find('topic_0121');
  assert(await page.isVisible('#item-proteomics'));
  await find('GO',/CAFA4/,1);
  await find('F1',/Open Problems/,2);
  await find('reuse',null,entries.filter(r=>r.uptake!=='Uptake unassessed').length);
  await find('https',null,0);
  await find('GIAB 2022',/Genome in a Bottle/,1);
  await find('scib 2022',/scIB/,1);
  await find('ProteinGym 2026',/ProteinGym/,1);
  await find('ProteoBench',null,0);
  assert.match(await page.innerText('#resource-hint'),/ProteoBench/);
  await find('Polaris',null,0);
  assert.match(await page.innerText('#resource-hint'),/Polaris retirement notice/);
  assert.doesNotMatch(await page.innerText('#resource-hint'),/wider search/i);
  assert.equal(await page.getAttribute('#resource-hint a','href'),'https://polarishub.io/');
  await find('drug discovery unmatched987',null,0);
  assert(await page.locator('#resource-hint').isHidden());
  await find('ProteoBench',null,0);
  assert.match(await page.innerText('#resource-hint'),/For a wider search, try ProteoBench/);
  await find('DOI: 10.1038/s41592-019-0425-8',/CellBench/,1);
  await find(entries[1].identifier,/ProteinGym/,1);
  await find('topic_4028',null,entries.filter(r=>r.edam_uris.some(u=>u.endsWith('4028'))).length);
  await page.click('#reset');
  await page.selectOption('[name=when]','2023');
  assert.equal(await visible.count(),entries.filter(r=>r.report_years.includes(2023)).length);
  await page.selectOption('[name=when]','2026');
  await page.click('#item-virtual-cell .meaning summary');
  const virtualLink=page.locator('#item-virtual-cell .catalogue-link');
  assert.match(await virtualLink.innerText(),/Bio Models · 2025/);
  assert.match(await page.getAttribute('#item-virtual-cell .record-name','href'),/virtual-cell-2026/);
  await page.selectOption('[name=when]','2025');
  assert.equal(await page.locator('#item-virtual-cell:visible').count(),1);
  assert.equal(await page.locator('#item-virtual-cell .paths-cell:last-child a').count(),2);
  assert.match(await page.getAttribute('#item-virtual-cell .record-name','href'),/virtual-cell-2025/);
  await page.click('#reset');
  await find('Virtual Cell Challenge',/Virtual Cell Challenge/,1);
  await find('LAB-Bench',/LAB-Bench/,2);
  assert.equal(await visible.locator('.catalogue-link').count(),1);
  await page.click('#item-lab-bench .meaning summary');
  assert(await page.locator('#item-lab-bench .catalogue-link').isVisible());
  assert(await page.locator('#item-lab-bench .meaning .evidence-link').first().isVisible());
  await find('BixBench3',/BixBench3/);
  await find('OmicBench',/OmicsBench/,4);
  assert.equal(await visible.locator('.catalogue-link').count(),1);
  await page.click('#item-omics-michigan .meaning summary');
  assert(await page.locator('#item-omics-michigan .catalogue-link').isVisible());
  assert(await page.locator('#item-omics-michigan .meaning .evidence-link').first().isVisible());
  await find('Docker',null);
  assert(await page.isVisible('#item-omics-michigan'));
  await page.click('#reset');
  assert.equal(await visible.count(),entries.length);
  await page.click('[data-lens=use]');
  await page.selectOption('[name=uptake]','Uptake unassessed');
  assert.equal(await visible.count(),entries.filter(r=>r.uptake==='Uptake unassessed').length);
  await page.click('[data-lens=use]');
  assert.equal(await page.inputValue('[name=uptake]'),'');
  await page.click('[data-lens=use]');
  assert.equal(await visible.count(),entries.length);
  await page.goto(local('benchmarks/cell-tracking.html'));
  for(const url of ['test.html#cell-tracking','test.html#cell-tracking-official','results.html#imaging']){
    assert(await page.isVisible('main a[href$="'+url+'"]'),url);
  }
  await page.click('[href$="#cell-tracking-official"]');
  assert(await page.isVisible('#cell-tracking-official .testbody'));
  await page.click('#cell-tracking-official a[href$="benchmarks/cell-tracking.html"]');
  assert(page.url().endsWith('benchmarks/cell-tracking.html'));
  await page.goto(local('benchmarks/lab-bench.html'));
  assert.match(await page.innerText('[href$="#labbench2"]'),/Newer benchmark · LABBench2/);
  await page.click('[href$="#labbench2"]');
  assert.match(await page.innerText('#labbench2 .testbody'),/LitQA3.*LitQA2/);
  assert.match(await page.innerText('#labbench2 .testlinks'),/Earlier benchmark · LAB-Bench/);
  await page.goto(local('test.html')+'#vials');
  assert.equal(await page.getAttribute('#vials','data-access'),'Subset');
  assert.match(await page.innerText('#vials .scope'),/161 public.*211/);
  assert.match(await page.innerText('#vials .testbody'),/50 private/);
  await page.goto(local('index.html'));
  assert.match(await page.innerText('#item-scbench-long'),/21 evaluations.*22/);
  assert.match(await page.innerText('#item-biomnibench-da'),/Paper v2.*2.0.0/);
  await page.click('.question-link');
  assert.equal(await page.locator('.path-list li').count(),comparisons.length);
  await page.locator('.path-list a').first().click();
  assert.equal(await page.locator('.duo .original').count(),2);
  assert(!await page.isVisible('.facilitator p'));
  await page.click('.facilitator summary');
  assert(await page.isVisible('.facilitator p'));
  await page.emulateMedia({media:'print'});
  assert(!await page.isVisible('.facilitator'));
  assert(await page.isVisible('.paper-response'));
  await page.emulateMedia({media:'screen'});
  await page.locator('.duo a[href$="#evidence"]').last().click();
  assert(await page.isVisible('#evidence ol'));
  await page.goto(local('reading.html'));
  await page.locator('#n').press('Home');assert.equal(await page.innerText('#precision'),'100%');
  await page.locator('#n').press('End');assert.equal(await page.innerText('#precision'),'10%');
  await page.emulateMedia({media:'print'});
  assert(await page.isVisible('.worksheet'));
  assert.match(await page.innerText('.worksheet'),/10\/40 = 25%/);
  assert(!await page.isVisible('#n'));
  await page.emulateMedia({media:'screen'});
  // Three reader paths, including the ambiguous project names and practice/official distinction.

  await page.goto(local('index.html'));
  await page.click('.puzzle');
  assert.match(await page.innerText('.rare-1'),/0 of 10/);
  await page.click('[for=rare-b]');
  assert(await page.isVisible('.rare-2'));assert(!await page.isVisible('.rare-1'));
  await page.keyboard.press('ArrowLeft');assert(await page.isVisible('.rare-1'));
  await page.emulateMedia({media:'print'});
  assert(await page.isVisible('.rare-1')&&await page.isVisible('.rare-2'));
  await page.emulateMedia({media:'screen'});
  await page.click('#rare a[href^="results"]');
  assert(page.url().endsWith('#single-cell'));
  await page.click('#single-cell a[href^="test"]');
  assert(await page.isVisible('#open-problems .testbody'));
  await page.goto(local('index.html'));
  await page.fill('input[name=q]','benchmaxxing');
  assert(await page.isVisible('#more-results [href="basics.html#open"]'));
  await page.fill('input[name=q]','OmicsBench');
  assert.equal(await visible.count(),4);
  assert(!await page.isVisible('#empty'));assert.match(await page.innerText('#results'),/^4 of /);
  await page.selectOption('#sort','az');
  const omics=page.waitForEvent('download');
  await page.click('#export');
  const list=fs.readFileSync(await (await omics).path(),'utf8').trim().split('\r\n');
  assert.equal(list.length,5);
  const names=await visible.locator('.record-name').allTextContents();
  names.forEach((name,i)=>assert(list[i+1].includes(name)));
  assert(list.some(row=>row.includes('test.html#omics-michigan')));
  await page.click('#item-omics-michigan .paths-cell a[href="test.html#omics-michigan"]');
  assert.match(await page.innerText('#omics-michigan .testbody'),/Docker/);
  const hits=page.locator('.testitem:visible');
  for(const [q,id] of [['bioimaging','cell-tracking'],['imaging','cell-tracking-official'],['segmentation','cell-tracking'],['microscopy','ivmicroscopy'],['Docker','omics-michigan'],['AnnData','omicverse'],['Harbor','biomni'],['bioinformatics agent','omics-michigan']]){
    await page.fill('input[name=q]',q);
    assert(await page.isVisible('#'+id+' summary'),q);
  }
  await page.fill('input[name=q]','OmicBench');
  assert.equal(await hits.count(),4);assert(await page.isVisible('#omics-note'));
  await page.selectOption('#finder [name=access]','Subset');
  assert.equal(await hits.count(),1);
  await page.reload();assert.equal(await hits.count(),1);
  await page.click('#clear-tests');assert.equal(await hits.count(),fw.access.length);
  for(const field of ['access','area','tool','gate']){
    for(const val of new Set(fw.access.map(r=>r[field]))){
      await page.selectOption('#finder [name='+field+']',val);
      assert.equal(await hits.count(),fw.access.filter(r=>r[field]===val).length);
    }
    await page.click('#clear-tests');
  }
  for (const domain of new Set(entries.filter(r=>r.tests.length).map(p=>p.domain))){
    await page.selectOption('#finder [name=area]',domain);
    const ids=entries.filter(p=>p.domain===domain).flatMap(p=>p.tests).sort();
    assert.deepEqual(await hits.evaluateAll(nodes=>nodes.map(el=>el.id).sort()),ids);
  }
  await page.click('#clear-tests');
  assert.match(await page.innerText('#cell-tracking summary'),/Practice · self-score/);
  assert.match(await page.innerText('#mystery summary'),/public preview/);
  for(const key of ['geneb','tdc-admet']){
    await page.goto(local('test.html')+'#'+key);
    assert.match(await page.innerText('#'+key+' summary'),/Score it yourself/);
    assert(await page.isVisible('#'+key+' .sources a'));
  }
  await page.fill('input[name=q]','zzz-missing-test');
  assert(await page.isVisible('#none-found'));
  await page.click('#clear-tests');
  await page.click('#finder + .bar [href*="Self-score"]');
  assert.equal(await hits.count(),fw.access.filter(r=>r.access==='Self-score').length);
  await page.goto(local('results.html'));
  await page.click('#biology a[href^="test"]');
  assert(await page.isVisible('#scbench .testbody'));
  await page.goto(local('results.html'));
  await page.click('.flip summary');
  assert.equal(await page.locator('.flip .winner').count(),2);
  await page.goto(local('results.html')+'#same-tests');
  assert(await page.isVisible('#same-tests table'));
  const biology=fw.boards.find(b=>b.id==='biology');
  assert.deepEqual(await page.locator('#same-tests tbody th').allTextContents(),biology.rows.map(r=>r[0]));
  await page.locator('#same-tests summary').focus();
  await page.keyboard.press('Enter');
  assert(!await page.isVisible('#same-tests table'));
  await page.keyboard.press('Space');
  assert(await page.isVisible('#same-tests table'));
  await page.click('#proteins [for=mode2]');
  assert.match(await page.innerText('#proteins .mode2 .stripe:first-of-type'),/GEMME/);
  await page.click('#imaging a[href$="#cell-tracking-official"]');
  assert(await page.isVisible('#cell-tracking-official .testbody'));
  await page.click('#cell-tracking-official a[href="test.html#cell-tracking"]');
  assert(await page.isVisible('#cell-tracking .testbody'));
  await page.goto(local('index.html'));
  await page.click('.fair-label');
  assert(page.url().endsWith('about.html#fair'));
  const dated=await browser.newPage();
  const day=86400000;
  for(const checked of new Set(fw.boards.map(b=>b.checked)))for(const n of [6,7]){
    const now=Date.parse(checked)+n*day;
    await dated.clock.setFixedTime(new Date(now));
    await dated.goto(local('results.html'));await dated.reload();
    assert.equal(await dated.locator('.stale:visible').count(),fw.boards.filter(r=>now-Date.parse(r.checked)>=7*day).length);
    for(const b of fw.boards)assert.equal(await dated.isVisible('#'+b.id+' .stale'),now-Date.parse(b.checked)>=7*day);
  }
  await dated.close();
  // Keep the independent board fixed when changing the launch chart.
  await page.goto(local('index.html')+'?q=Humanity%27s+Last+Exam');
  await page.click('#more-results a[href="frontier.html#hle-diamond"]');
  assert(await page.isVisible('#hle-diamond table'));
  await page.goto(local('results.html')+'?q=HealthBench');
  assert(await page.isVisible('#matching-reports a[href$="#healthbench-professional"]'));
  await page.goto(local('results.html')+'?q=DeepSeek');
  assert.match(await page.getAttribute('#science a[href$="#model-chart"]','href'),/plot=science&q=DeepSeek/);
  await page.click('#matching-reports a[href$="#model-chart"]');
  assert.equal(await page.inputValue('#weight-choice'),'DeepSeek V4.1 Flash');
  assert.equal(await page.innerText('#model-gap strong'),'6.66 percentage points lower');
  await page.click('[for=plot-terminal-science]');
  await page.selectOption('#reference-choice','Gemini 4 Neon');
  await page.click('[for=show-3]');
  const shared=new URL(page.url());
  assert.equal(shared.searchParams.get('provider'),'google');
  assert.equal(shared.searchParams.get('plot'),'terminal-science');
  assert.equal(shared.searchParams.get('model'),'DeepSeek V4.1 Flash');
  assert.equal(shared.searchParams.get('reference'),'Gemini 4 Neon');
  await page.reload();
  assert.equal(await page.innerText('#model-gap strong'),'67.14 percentage points lower');
  await page.goto(local('results.html')+'?q=Gemini+4+Neon');
  await page.click('#matching-reports a[href$="#terminal-science"]');
  assert.equal(await page.innerText('.release:visible .match'),'Gemini 4 Neon');
  assert.equal(await page.locator('#independent>.report .rank').count(),2);
  assert.deepEqual(await page.locator('.uncertainty b').allTextContents(),['0.4 points','4.0 points']);
  const saved=await page.innerText('#independent>.report');
  for(const [index,leader] of ['Claude Opus 5.6','GPT-6.3 Astra','Gemini 4 Neon'].entries()){
    await page.click('label[for=show-'+(index+1)+']');
    assert.equal(await page.innerText('.release:visible .leading th span:first-child'),leader);
    assert.equal(await page.innerText('#independent>.report'),saved);
    assert.equal(await page.locator('.release:visible').count(),1);
  }
  assert.equal(new URL(page.url()).searchParams.get('provider'),'google');
  await page.reload();
  assert(await page.isChecked('#show-3'));
  await page.goto(local('frontier.html')+'#healthbench-professional');
  assert.equal(await page.innerText('#healthbench-professional em'),'Unreported');
  await page.goto(local('frontier.html')+'#intelligence-index');
  assert(!(await page.locator('#intelligence-index table').allInnerTexts()).join('').includes('%'));
  await page.goto(local('frontier.html')+'#three-attempts');
  assert(await page.isVisible('#three-attempts table'));
  await checkLive(browser,errors);
  const files=['index.html','test.html','results.html','frontier.html','basics.html','walkthrough.html','about.html','reading.html','questions.html',...comparisons.map(x=>'compare/'+x.slug+'.html'),...records.map(r=>'benchmarks/'+r.slug+'.html')];
  for (const file of files) {
   await page.goto(local(file));
   await page.evaluate(()=>document.querySelectorAll('details').forEach(e=>e.open=true));
   for(const width of [1440,1024,760,390,320]){
     await page.setViewportSize({width,height:840});
     const overflow=await page.evaluate(()=>[...document.querySelectorAll('html,main,aside,table,.record,.layout,.notes,.prose,.sheet,.feature,.dictionary,summary,.hero,nav,footer')].filter(el=>el.clientWidth && el.scrollWidth>el.clientWidth+1).map(el=>el.className||el.tagName));
     if(overflow.length)errors.push([file,width,overflow]);
   }
   {
     await page.setViewportSize({width:1280,height:840});
     await page.addScriptTag({content:axe.source});
     const violations=await page.evaluate(async()=>(await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}})).violations.map(v=>[v.id,v.nodes[0].target,v.nodes[0].failureSummary]));
     if(violations.length) errors.push([file,violations]);
   }
  }
  const offline=await browser.newPage({javaScriptEnabled:false});
  await offline.goto(local('index.html'));assert.equal(await offline.locator('#rows li:visible').count(),entries.length);
  // Check exact project identities without requesting any external content.
  const home='https://michalie.github.io/';
  const models='bio-foundation-models-wiki/#bfm-',agents='autonomous-stem-agents-wiki/#asa-';
  const companions={
    ai4sci:agents+'ai4sci-bench',geneb:models+'geneb','tdc-admet':models+'therapeutics-data-commons-tdc',
    'virtual-cell':models+'virtual-cell-challenge',proteingym:models+'proteingym',
    'open-problems':models+'open-problems-in-single-cell-analysis',
    'lab-bench':agents+'lab-bench',scbench:agents+'scbench','scbench-long':agents+'scbench-long',
    bixbench:agents+'bixbench',bix3:agents+'bixbench3',bioxarena:agents+'bioxarena',
    bioxpro:agents+'bioxarena-pro','omics-michigan':agents+'omicsbench',
    spatial:agents+'spatialbench',tbs:agents+'terminal-bench-science'
  };
  assert.equal(await offline.locator('#rows .catalogue-link').count(),Object.keys(companions).length);
  assert.equal(await offline.locator('#rows .task:visible').count(),entries.length);
  assert.equal(await offline.locator('#rows .test-option span:visible').count(),fw.access.length);
  await offline.click('#item-proteingym .meaning summary');
  assert((await offline.innerText('#item-proteingym')).includes(bySlug.get('proteingym').finding));
  for(const [slug,ref] of Object.entries(companions)){
    const row=offline.locator('#item-'+slug), link=row.locator('.catalogue-link');
    assert.equal(await link.getAttribute('href'),home+ref,slug);
    assert.equal(await link.getAttribute('rel'),'noreferrer');
    assert((await link.getAttribute('aria-label')).includes(await row.locator('.record-name').textContent()));
  }
  assert.equal(await offline.locator('footer a[href="'+home+'"]').count(),1);
  await offline.goto(local('walkthrough.html'));
  assert(await offline.locator('.trust a[href="'+home+'agent-risk-atlas/#B5"]').isVisible());
  await offline.goto(local('about.html'));
  assert.match(await offline.innerText('a[href="https://polarishub.io/"]'),/retirement notice/);
  await offline.goto(local('benchmarks/proteingym.html'));await offline.click('[for=mode2]');assert(await offline.isVisible('.mode2'));
  await offline.goto(local('questions.html'));await offline.locator('.path-list a').first().click();
  assert(await offline.isVisible('.duo'));
  await offline.goto(local('reading.html'));assert(await offline.isVisible('.worksheet'));
  await offline.click('[for=rare-b]');assert(await offline.isVisible('.rare-2'));
  await offline.goto(local('test.html'));assert.equal(await offline.locator('.testitem:visible').count(),fw.access.length);
  await offline.click('#omics-michigan summary');assert(await offline.isVisible('#omics-michigan .testbody'));
  await offline.goto(local('results.html'));await offline.click('[for=mode2]');assert(await offline.isVisible('.mode2'));
  await offline.click('#same-tests summary');
  assert(await offline.isVisible('#same-tests table'));
  await offline.goto(local('frontier.html'));
  for(const id of ['investigation','science','terminal-science']) {
    await offline.click('[for=plot-'+id+']');
    assert.equal(await offline.locator('[data-plot="'+id+'"] tbody tr:visible').count(),8);
    assert.equal(await offline.locator('.bar-plot:visible').count(),1);
    assert.equal(await offline.locator('.check-chart:visible').count(),0);
  }
  await offline.click('[for=show-3]');
  assert.equal(await offline.innerText('.release:visible .leading th span:first-child'),'Gemini 4 Neon');
  assert(await offline.isHidden('.live button'));
  await offline.click('#hle-diamond summary');
  assert(await offline.isVisible('#hle-diamond table'));
  assert.deepEqual(errors,[]);
  console.log('Browser QA passed · all pages at five widths · offline and no-JS · filters, export, keyboard and exercises · automated accessibility checks on '+files.length+' pages.');
 } finally {await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
