'use strict';
document.documentElement.classList.add('js');
const $ = selector => document.querySelector(selector);
const $$ = selector => Array.from(document.querySelectorAll(selector));
const form = $('#filters');

// WebKit can leave focus on the document after a click on a radio label.
// Keep the control ready for the next arrow key without jumping the page.
for (const radio of $$('.switch input[type=radio]')){
  radio.onchange=()=>radio.focus({preventScroll:true});
}
if($('#print'))$('#print').onclick=()=>window.print();
function showSection(){
  const target=document.getElementById(location.hash.slice(1));
  if(target?.tagName==='DETAILS')target.open=true;
}
window.addEventListener('hashchange',showSection);
showSection();
const safeQuery = new URLSearchParams(location.search);
const back = $('#back');
if (back && safeQuery.has('from')) {
  const prior = new URLSearchParams(safeQuery.get('from'));
  back.href = '../index.html?' + prior.toString() + '#catalogue';
}
// The tool finder and reading suggestions share a small prefix matcher.
function terms(value){
  return String(value).normalize('NFD').replace(/\p{Diacritic}/gu,'').toLowerCase()
    .replace(/omics?\s*bench\b/g,'omicsbench').replace(/single[- ]?cell/g,'singlecell')
    .replace(/scbench[- ]long/g,'scbenchlong').replace(/agents\b/g,'agent').replace(/\b(bio)?imaging\b/g,'bioimaging')
    .replace(/\bmicroscop\w*/g,'microscopy').replace(/\bgpqa\s*diamond/g,'gpqa diamond')
    .match(/[\p{L}\p{N}]+/gu)||[];
}
function matchExtra(text,q){
  const words=terms(text);
  const keys=terms(q);
  return keys.length && keys.every(k=>words.some(w=>w===k||(k.length>=3&&w.startsWith(k))));
}
// Name lookups use only the labels printed with scores, never a mention in prose.
function matchesName(name, query) {
  const words = s => s.toLowerCase().match(/[\p{L}]+|\d+(?:\.\d+)*/gu) || [];
  const parts=words(query), label=words(name);
  return parts.length>0 && parts.every(p=>label.some(w=>w===p||(/^\p{L}{3}/u.test(p)&&w.startsWith(p))));
}

function matchesTopic(title,query){
  const aliases={'HLE-Diamond':'Humanity’s Last Exam','AA Intelligence Index':'Artificial Analysis',
    'Terminal-Bench-Science 0.1':'TBS','Model graph':'open weights on-prem local models'};
  const keys=terms(query);
  return (keys.length>1 || keys[0]?.length>=3) && matchExtra(title+' '+(aliases[title]||''),query);
}

if ($('#lookup')) {
  const lookup=$('#lookup'), input=lookup.elements.q;
  const clear=$('#clear-lookup'), links=$('#matching-boards'), sources=$('#sources');
  const reports=$('#matching-reports');
  const topics=Array.from(reports.querySelectorAll('a'),a=>({
    a,names:JSON.parse(a.dataset.names),target:a.hash
  }));
  // Keep the complete table and setup visible. One protein appears in both assay views.
  const groups=$$('.board').map(section=>({
    section,
    rows:Array.from(section.querySelectorAll('.numbers tbody tr, .stripe'))
  })).filter(group=>group.rows.length);
  function lookupName(update) {
    const q=input.value.trim();
    clear.hidden=!q;
    links.replaceChildren();
    for (const {section,rows} of groups) {
      const graph=section.querySelector('a[href$="#model-chart"]');
      if(graph)graph.href='frontier.html?'+new URLSearchParams({plot:section.id,...(q?{q}:{})})+'#model-chart';
      const names=new Set();
      for (const row of rows) {
        const label=row.firstElementChild.textContent;
        const found=!!q && matchesName(label,q);
        row.classList.toggle('match',found);
        if(found)names.add(label);
      }
      if(!names.size)continue;
      const a=document.createElement('a');
      a.href='#'+section.id;
      a.textContent=section.dataset.title+' →';
      links.append(a);
    }
    const count=links.childElementCount;
    for (const {a,names,target} of topics) {
      a.hidden=!q || !(names.some(name=>matchesName(name,q)) || matchesTopic(a.textContent,q));
      a.href='frontier.html?'+new URLSearchParams({q})+target;
    }
    reports.hidden=!reports.querySelector('a:not([hidden])');
    $('#matches').textContent=!q?'':count?
      'Matches in '+count+(count===1?' comparison here.':' comparisons here.')+' Open a comparison for the highlighted rows.':
      !reports.hidden?'Found in frontier reports. No match in the selected rows on this page.':
      'No match in the selected rows. The full results may include this name.';
    sources.open=!!q&&!count;
    $('#all-comparisons').hidden=!!q;
    if(update){
      const search=q?'?'+new URLSearchParams({q}):'';
      try {history.replaceState(null,'',location.pathname+search)} catch {}
    }
  }
  const restore=()=>{
    input.value=new URLSearchParams(location.search).get('q')||'';
    lookupName(false);
    if(location.hash==='#sources')sources.open=true;
  };
  input.oninput=()=>lookupName(true);
  lookup.onsubmit=e=>{e.preventDefault();lookupName(true)};
  clear.onclick=()=>{input.value='';sources.open=false;lookupName(true);input.focus()};
  window.addEventListener('pageshow',restore);
  window.addEventListener('popstate',restore);
  restore();
}

const searchForm=form || $('#finder') || $('#lookup');
if(searchForm)document.addEventListener('keydown',e=>{
  if(e.key==='/'&&!e.metaKey&&!e.ctrlKey&&!e.altKey&&!e.target.isContentEditable&&!/INPUT|SELECT|TEXTAREA/.test(e.target.tagName)){
    e.preventDefault();searchForm.elements.q.focus();
  }
});
// Related comparisons and readings never add rows to the catalogue or export.
function suggestReading(query) {
  const box=$('#more-results');
  box.replaceChildren();
  for(const [id,title] of Object.entries(JSON.parse(box.dataset.topics))) {
    if(!matchesTopic(title,query))continue;
    const link=document.createElement('a');
    link.href='frontier.html#'+id;
    link.textContent=title+' · compare frontier models →';
    box.append(link);
  }
  for(const [text,label,href] of [
    ['benchmaxxing benchmaxing contamination leakage training exposure shortcuts open closed hidden public test set','Was the test already familiar?','basics.html#open'],
    ['benchmark leaderboard index reference study challenge live independent provider evaluation','How benchmarks work','basics.html'],
    ['rare cell single-cell accuracy recall precision rare labels','The 99% accuracy puzzle','reading.html#rare'],
    ['FAIR reuse licences metadata EDAM Bioschemas','FAIR status','about.html#fair']
  ]) {
    if(!matchExtra(text,query))continue;
    const link=document.createElement('a');
    link.href=href; link.textContent=label;
    box.append(link);
  }
  box.hidden=!box.childElementCount;
}

if (form) {
  const directory=JSON.parse($('#directory-data').textContent);
  const data=directory.projects;
  const scorable=new Set(JSON.parse(form.dataset.scorable));
  const editions=new Map(JSON.parse($('#search-data').textContent).map(r=>[r.slug,r]));
  const [boards,tests]=JSON.parse($('#extras-data').textContent);
  const elements = $$('#rows li');
  const lenses = $$('.quick button');
  const more = $('.more'), advanced = $('#advanced');
  function expand(show){
    advanced.hidden=!show;
    more.setAttribute('aria-expanded',String(show));
  }
  more.onclick=()=>expand(advanced.hidden);
  const sort = $('#sort');
  const cols = ['q','domain','stage','design','uptake','when','access','gate','tool','result_kind'];
  const normalize = s => String(s).toLowerCase().normalize('NFD')
    .replace(/\p{Diacritic}/gu,'').replace(/[‐‑–—−_-]+/g,' ').replace(/\s+/g,' ').trim();
  const flatten = obj => typeof obj === 'object' && obj !== null ?
    Object.values(obj).map(flatten).join(' ') : String(obj ?? '');
  // Expand a small, auditable set of common variations on both sides of the search.
  const forms = new Map([
    ['merging','integration'],['merge','integration'],['integrating','integration'],['integrate','integration'],['integrated','integration'],
    ['reproduce','reproducibility'],['reproduces','reproducibility'],['reproduced','reproducibility'],
    ['reproducible','reproducibility'],['reproduction','reproducibility'],['analyses','analysis'],['mutations','mutation'],['effects','effect'],['compounds','compound'],
    ['llms','llm'],['agents','agent'],['genes','gene'],['proteins','protein'],['cells','cell'],
    ['datasets','dataset'],['variants','variant'],['labels','label'],
    ['models','model'],['benchmarks','benchmark'],['assays','assay'],['predictions','prediction'],
    ['annotate','annotation'],['annotating','annotation'],['predict','prediction'],['predicting','prediction']
  ]);
  const tokenize = text => (normalize(text)
    .replace(/\blab\s*bench/g,'labbench').replace(/\bomics?\s*bench\b/g,'omicsbench').replace(/\b(bio)?imaging\b/g,'bioimaging')
    .replace(/\bmicroscop\w*/g,'microscopy').replace(/\bscbench long\b/g,'scbenchlong')
    .replace(/\bsingle\s*cell\b/g,'singlecell').replace(/\bscrna\s*seq\b/g,'scrna rna seq').replace(/\brnaseq\b/g,'rna seq')
    .match(/[\p{L}\p{N}]+(?:\.[0-9]+)*/gu)||[]).map(term=>forms.get(term)||term);
  const filler = new Set('a an the do does did have had is are was were can could would should what which how why when where my your i we to in for on and at of with or if it be you from that this will has help find deal compare any there up by as'.split(' '));
  // Keep URLs and administrative fields out of prose. AI, GO and F1 should not
  // match a domain name, a verb in a paragraph or a few characters in a UUID.
  const index = data.map((r,i) => {
    const readings=r.editions.map(key=>editions.get(key));
    const routes=r.tests.map(key=>tests[key]);
    const b=boards[r.board];
    const tags=[r.name,r.slug,r.stage,r.domain,r.access,r.result_kind,r.edam_labels,r.tools];
    if(['Agent evaluation','Model evaluation'].includes(r.stage))tags.push('AI','artificial intelligence');
    const text=[r.task,r.question,r.design,r.route_labels];
    const ids=[r.identifier,...r.member_ids,...r.edam_uris];
    const years=new Set(r.report_years);
    for(const e of readings) {
      tags.push(e.name,e.slug,e.keywords,e.edam.label,e.edition);
      ids.push(...e.sources.map(s=>s.url));
      years.add(e.reference_year);
      for(const src of e.sources)years.add(src.year);
      for(const y of flatten([e.edition,e.guide?.notes]).match(/\b(?:19|20)\d{2}\b/g)||[])years.add(Number(y));
      text.push(e.question,e.finding,e.limit,e.check,e.event,e.guide,e.sources.map(s=>s.title));
    }
    for(const t of routes) {
      tags.push(t.name,t.id,t.area,t.tool,t.org,t.keywords);
      text.push(t.question,t.scope,t.check,t.run,t.gate,t.links.map(s=>s[0]));
      ids.push(...t.links.map(s=>s[1]));
    }
    if(b) {
      tags.push(b.name,b.area,b.id,b.metric,b.rows.map(row=>row[0]));
      text.push(b.question,b.operator,b.limit,b.takeaway,b.columns,b.rows);
      ids.push(b.source,...(b.evidence||[]).map(s=>s[1]));
      if(b.updated)years.add(Number(b.updated.slice(0,4)));
    }
    const snapshot=elements[i].querySelector('.paths-cell a[href^="results.html#"]');
    const rows=b?.rows || (r.slug==='proteingym'?readings[0].guide.table.rows:[]);
    return {
      readings, routes, years, ids:ids.map(x=>x.toLowerCase()),
      names:rows.map(row=>row[0]),snapshot,base:snapshot?.getAttribute('href'),
      tags:new Set([...tokenize(flatten(tags)),tokenize(r.name).join('')]),
      words:new Set(tokenize(flatten(text)))
    };
  });
  function makeSearch(query) {
    const raw = query.trim().toLowerCase().replace(/^doi:\s*/,'').replace(/[.,?]+$/,'');
    if(!raw)return ()=>0;
    if(/^(?:https?:\/\/|urn:|10\.\d{4,9}\/|topic_|[0-9a-f]{8}-[0-9a-f]{4}-)/.test(raw)){
      const id=raw.replace(/^https?:\/\/(?:dx\.)?doi\.org\//,'');
      return (_,i)=>id&&index[i].ids.some(value=>value.includes(id))?1:-1;
    }
    const tokens=tokenize(raw);
    const meaningful=tokens.filter(w=>!filler.has(w));
    // “Reuse” on its own is a shortcut. In a subject query, show the subject and its review status.
    const subjects=meaningful.filter(w=>w!=='reuse');
    const terms=subjects.length?subjects:meaningful.length?meaningful:tokens;
    // Exact subject tags come before mentions in narrative text or a cited title.
    return (r,i)=>{
      if(!terms.length)return -1;
      const item=index[i];
      let score=0;
      for(const w of terms){
        if(/^(19|20)[0-9]{2}$/.test(w)){
          if(!item.years.has(Number(w)))return -1;
          score+=r.report_years.includes(Number(w))?4:1;
        }else if(w==='reuse'){
          if(r.uptake==='Uptake unassessed')return -1;
        }else if(item.tags.has(w))score+=4;
        else if(w.length<=2)return -1;
        else if(item.words.has(w))score+=2;
        else if(!/^[0-9]/.test(w)&&[...item.tags,...item.words].some(t=>t.startsWith(w)))score++;
        else return -1;
      }
      return score;
    };
  }
  function conflict(view) {
    if(view==='use'&&form.elements.uptake.value==='Uptake unassessed')return 'uptake';
    return '';
  }
  const outward=[
    [/proteobench|mass spec|proteomic/i,'ProteoBench','https://proteobench.readthedocs.io/en/stable/'],
    [/\bpolaris\b/i,'Read the Polaris retirement notice','https://polarishub.io/','The team is retiring Polaris. '],
    [/omnibenchmark/i,'Omnibenchmark','https://docs.omnibenchmark.org/latest/'],
    [/\bdome\b/i,'DOME Registry','https://registry.dome-ml.org/'],
    [/openebench|splicing|metabolomic/i,'OpenEBench','https://openebench.bsc.es/']
  ];
  const signalOrder = Array.from(form.elements.uptake.options).map(o=>o.value);
  const readingLinks=$$('#rows a[href^="benchmarks/"]').map(a=>[a,...a.getAttribute('href').split('#')]);
  let lens='',filtered=[];
  function restore() {
    const params = new URLSearchParams(location.search);
    for(const name of cols) {
      const field = form.elements[name];
      field.value=params.get(name)||'';
      if(field.selectedIndex===-1)field.selectedIndex=0;
    }
    sort.value = params.get('sort')||'';
    if (sort.selectedIndex===-1)sort.selectedIndex=0;
    lens=lenses.some(b=>b.dataset.lens===params.get('view'))?params.get('view'):'';
    if(params.get('view')==='new'&&!params.has('when'))form.elements.when.value=form.dataset.year;
    refresh(false);
  }
  function refresh(push=true) {
    if(conflict(lens))lens="";
    const params=new URLSearchParams();
    for(const name of cols)if(form.elements[name].value.trim())params.set(name,form.elements[name].value.trim());
    if(lens)params.set('view',lens);
    if(sort.value)params.set('sort',sort.value);
    const query=params.toString();
    if (push) {
      try {history.replaceState(null,'',location.pathname+(query?'?'+query:'')+location.hash);}
      catch { /* Restricted file viewers can still filter in memory. */ }
    }
    const q=params.get('q')||'';
    const search=makeSearch(q);
    const rows=data.map((r,i)=>{
      const named=!!q && index[i].names.some(name=>matchesName(name,q));
      return {r,i,named,score:named?Math.max(1,search(r,i)):search(r,i)};
    });
    sort.options[0].textContent=params.has('q')?'Best match':'Catalogue order';
    const when=params.get('when');
    const chosenYear=when||(params.get('q')||'').match(/\b(?:19|20)\d{2}\b/)?.[0];
    const access=params.get('access');
    const gate=params.get('gate');
    const tool=params.get('tool');
    const hasTestFilter=!!(gate||access||tool);
    const showUse=lens==='use'||params.has('uptake')||sort.value==='use'||terms(params.get('q')||'').includes('reuse');
    // Match both conditions on the same route, e.g. hosted submission vs public practice.
    const matchRoute=t=>(!tool||t.tool===tool)&&(!gate||t.gate===gate)&&(!access||
      (access==='scorable'?scorable.has(t.access):t.access===access));
    const matches = ({r,i,score}) => score>=0 &&
      ['domain','stage','design','uptake','result_kind'].every(k=>!params.has(k)||params.get(k)===r[k]) &&
      (!when||index[i].readings.some(e=>when===String(e.report_year)||
        (when===e.event&&(!e.report_year||String(e.report_year)===form.dataset.year))));
    const newest = r=>Math.max(0,...r.report_years);
    const oldest = r=>Math.min(Infinity,...r.report_years);
    const cmp={
      az:(a,b)=>a.name.localeCompare(b.name,'en'),
      latest:(a,b)=>newest(b)-newest(a),
      oldest:(a,b)=>oldest(a)-oldest(b),
      use:(a,b)=>signalOrder.indexOf(a.uptake)-signalOrder.indexOf(b.uptake),
      domain:(a,b)=>a.domain.localeCompare(b.domain,'en')
    }[sort.value];
    if(cmp)rows.sort((a,b)=>cmp(a.r,b.r)||a.i-b.i);
    else rows.sort((a,b)=>b.score-a.score || a.i-b.i);
    const pool=rows.filter(matches);
    const candidates=pool.filter(({i})=>!hasTestFilter||index[i].routes.some(matchRoute));
    filtered=candidates.filter(({r})=>r.lenses.includes(lens));
    const visible=new Set(filtered.map(e=>e.i));
    const list=$('#rows');
    for (const [position,{i}] of rows.entries()) {
      const node=elements[i];
      node.hidden=!visible.has(i);
      if(list.children[position]!==node)list.insertBefore(node,list.children[position]);
    }
    const n=filtered.length;
    for(const btn of lenses){
      btn.setAttribute('aria-pressed',String(lens===btn.dataset.lens));
      const count=candidates.filter(({r})=>r.lenses.includes(btn.dataset.lens)).length;
      btn.querySelector('b').textContent=count;
      // Choosing documented reuse can itself clear a conflicting uptake filter.
      btn.disabled=!count && !!btn.dataset.lens && lens!==btn.dataset.lens&&!conflict(btn.dataset.lens);
    }
    for(const [a,path,hash] of readingLinks){
      a.setAttribute('href',path+(query?'?from='+encodeURIComponent(query):'')+(hash?'#'+hash:''));
    }
    suggestReading(q);
    const lookup=$('#lookup-tip');
    const named=rows.some(row=>row.named);
    const topicLink=$('#more-results a[href^="frontier.html"]');
    lookup.hidden=!q || (!named && (n>0 || !!topicLink));
    lookup.querySelector('a').href='results.html?'+new URLSearchParams({q});
    $('#results').textContent=(n===rows.length?n:n+' of '+rows.length)+' entries';
    $('#empty').hidden=!!n||!$('#more-results').hidden;
    $('#test-tip').hidden=lens!=='test'||!n;
    $('#scorable').hidden=!!access||!filtered.some(({r})=>r.scorable);
    $('#methods').hidden=!!tool||!filtered.some(({r})=>r.tools.includes('Method or server'));
    $('.column-labels').hidden=!n;
    $('.bar .tools').hidden=!n;
    if(!push&&($$('.advanced select').some(el=>params.has(el.name))||
        $$('.advanced button').some(btn=>btn.dataset.lens===lens)))expand(true);
    const hintLink=$('#resource-hint');
    const resource=outward.find(([re])=>re.test(params.get('q')||''));
    hintLink.hidden=!!n||!resource;
    if(!n&&resource){
      const link=document.createElement('a');
      link.textContent=resource[1]+' ↗';link.href=resource[2];
      link.rel='noreferrer';
      hintLink.replaceChildren(resource[3] ?? 'For a wider search, try ',link);
    }
    $('#export').disabled=!n;
    $('#reset').hidden=!query;
    const hint=$('#tip');
    const messages=[];
    if(lens==='recent')messages.push('Most recent additions to the index · v'+data.find(r=>r.lenses.includes('recent')).since+'. Publication dates may be earlier.');
    if(lens==='compare')messages.push('Snapshots show a dated comparison. Boards open the source. Provider links show results reported by model developers.');
    if(terms(params.get('q')||'').includes('omicsbench'))messages.push('Check the organisation. Several projects use almost the same name.');
    const selected=$$('.advanced select').filter(el=>el.value).map(el=>el.selectedOptions[0].textContent);
    const hiddenView=$('.advanced button[aria-pressed=true]');
    if(hiddenView)selected.push(hiddenView.firstChild.textContent.trim());
    if(hasTestFilter){
      const excluded=pool.filter(({r})=>!r.tests.length).length;
      messages.push('Tool and scoring filters cover documented testing routes only.'+
        (excluded?' '+excluded+(excluded===1?' entry has':' entries have')+' no route listed.':''));
    }
    if(/\b(?:19|20)\d{2}\b/.test(params.get('q')||''))messages.push('Search includes editions, citations and board updates. Use Report date for the year a guide or brief covers.');
    if(selected.length)messages.push(selected.join(' · '));
    if(showUse)messages.push('Multiple reuse studies means at least two cited applications. Authors and versions may overlap. Unassessed entries may also be widely used.');
    if(when||['latest','oldest'].includes(sort.value))messages.push('Dates refer to reports covered in guides and briefs. Entries without a report date sort last.');
    hint.textContent=messages.join(' ');
    hint.hidden=!messages.length;
    for(const {i,r,named} of filtered){
      const el=elements[i];
      const {snapshot,base}=index[i];
      if(snapshot)snapshot.setAttribute('href',named?base.replace('#','?'+new URLSearchParams({q})+'#'):base);
      const options=el.querySelectorAll('.test-option');
      // Keep every route and edition visible, but open the one the reader asked for.
      const title=el.querySelector('.record-name');
      const readings=el.querySelectorAll('.paths-cell:last-child a');
      const chosen=index[i].readings.findIndex(e=>chosenYear===String(e.report_year));
      const route=index[i].routes.findIndex(matchRoute);
      const result=el.querySelector('.paths-cell a');
      const reading=readings[Math.max(0,chosen)];
      const test=options[route]?.querySelector('a');
      // Explicit visitor goals take priority over a secondary filter.
      let target=reading||test||result;
      if(lens==='compare'||(params.has('result_kind')&&lens!=='test'&&lens!=='guides'))target=result;
      else if(lens==='test'||(hasTestFilter&&lens!=='guides'))target=test;
      else if(named&&!lens&&!when&&snapshot)target=snapshot;
      title.setAttribute('href',target.getAttribute('href'));
      title.setAttribute('aria-label',r.name+' · '+target.textContent.trim()+(target.protocol==='https:'&&target.origin!==location.origin?' · external source':''));
      const note=el.querySelector('.detail-note');
      const info=[];
      if(params.has('design'))info.push(r.design);
      if(showUse)info.push(r.uptake);
      note.textContent=info.join(' · '); note.hidden=!info.length;
    }
  }
  $('#methods').onclick=()=>{
    form.elements.tool.value='Method or server';
    refresh(); form.elements.tool.focus({preventScroll:true});
  };
  $('#scorable').onclick=()=>{
    form.elements.access.value='scorable';
    refresh(); form.elements.access.focus({preventScroll:true});
  };
  function reset(){
    form.reset(); sort.value=''; lens='';refresh();form.elements.q.focus({preventScroll:true});
  }
  $('#reset').onclick=reset;
  $('#empty-reset').onclick=reset;
  form.onsubmit=e=>{e.preventDefault();refresh()};
  form.addEventListener('input',()=>refresh());

  sort.onchange=()=>refresh();
  for(const btn of lenses)btn.onclick=()=>{
    // Switching views retains the search and advanced filters. Clear filters resets them all.
    lens=lens===btn.dataset.lens?'':btn.dataset.lens;
    const clear=conflict(lens);
    if(clear)form.elements[clear].value='';
    refresh();
  };
  window.addEventListener('popstate',restore);
  window.addEventListener('pageshow',restore);
  $('#export').onclick=()=>{
    const fields=JSON.parse($('#export-cols').textContent);
    const quote=s=>'"'+String(s??'').replace(/"/g,'""')+'"';
    const lines=[fields.join(',')];
    for(const {r} of filtered){
      const flat={...directory,...r};
      lines.push(fields.map(key=>quote(Array.isArray(flat[key])?flat[key].join(' | '):flat[key])).join(','));
    }
    const a=document.createElement('a');
    a.href=URL.createObjectURL(new Blob([lines.join('\r\n')+'\r\n'],{type:'text/csv;charset=utf-8'}));
    a.download='life-science-benchmarks-'+filtered.length+'.csv';
    document.body.append(a);a.click();a.remove();
    setTimeout(()=>URL.revokeObjectURL(a.href),1000);
  };
  restore();
}
if ($('#exercise')){
  const slider=$('#n');
  slider.oninput=()=>{
    $('#size').value=slider.value;
    $('#precision').textContent=Number((1000/Number(slider.value)).toFixed(1))+'%';
    $('#frac').textContent='10 of '+slider.value+' reported';
  };
  slider.oninput();
}
let shut=[];
window.addEventListener('beforeprint',()=>{shut=$$('details:not([open])');shut.forEach(el=>el.open=true)});
window.addEventListener('afterprint',()=>shut.forEach(el=>el.open=false));

if($('#finder')){
  const finder=$('#finder');
  const fields=['q','area','tool','access','gate'];
  const tests=$$('.testitem').map(item=>({item,text:[item.id,item.dataset.identifier,item.dataset.area,item.dataset.domain,
    item.dataset.tool,item.dataset.access,item.dataset.keywords,item.textContent].join(' ')}));
  function filterTests(update){
    const params=new URLSearchParams();
    for(const field of fields){
      const value=finder.elements[field].value.trim();
      if(value)params.set(field,value);
    }
    const q=params.get('q');
    let n=0;
    for(const {item,text} of tests){
      const match=fields.slice(1).every(k=>!params.has(k)||params.get(k)===item.dataset[k]||
        (k==='area'&&params.get(k)===item.dataset.domain));
      item.hidden=!match||!!(q&&!matchExtra(text,q));
      if(!item.hidden)n++;
    }
    $('#omics-note').hidden=!q||!terms(q).includes('omicsbench');
    $('#found').textContent=n+' of '+tests.length+' testing routes';
    $('#clear-tests').hidden=!params.size;
    $('#none-found').hidden=!!n;
    if(update){
      const hash=location.hash==='#finder'?'#finder':'';
      try{history.replaceState(null,'',location.pathname+(params.size?'?'+params:'')+hash)}catch{}
    }
  }
  function restoreTests(){
    const params=new URLSearchParams(location.search);
    for(const field of fields){
      const el=finder.elements[field];
      el.value=params.get(field)||'';
      if(el.selectedIndex===-1)el.selectedIndex=0;
    }
    filterTests(false);
    const target=document.getElementById(location.hash.slice(1));
    if(target?.classList.contains('testitem')){
      if(target.hidden){finder.reset();filterTests(false)}
      target.open=true;
      target.scrollIntoView();
    }
  }
  finder.oninput=()=>filterTests(true);
  finder.onsubmit=e=>{e.preventDefault();filterTests(true)};
  $('#clear-tests').onclick=()=>{finder.reset();filterTests(true);finder.elements.q.focus()};
  window.addEventListener('popstate',restoreTests);
  window.addEventListener('hashchange',restoreTests);
  restoreTests();
}
if ($('.frontier')) {
  const q=safeQuery.get('q');
  if(q){
    for(const name of $$('.report tbody th span:first-child')){
      if(matchesName(name.textContent,q))name.classList.add('match');
    }
    if($('#three-attempts .match'))$('#three-attempts').open=true;
  }
  // Keep the selected launch chart in a copied URL, including a model lookup.
  const choices=$$('.providers input');
  const chosen=choices.find(r=>r.value===safeQuery.get('provider')) ||
    choices.find(r=>r.labels[0].nextElementSibling.querySelector('.match'));
  if(chosen)chosen.checked=true;
  for(const choice of choices)choice.addEventListener('change',()=>{
    const url=new URL(location.href);
    url.searchParams.set('provider',choice.value);
    try {history.replaceState(null,'',url)} catch {}
  });
}
for(const section of $$('.board[data-checked],.frontier [data-checked]')){
  const today=new Date().toISOString().slice(0,10);
  if(Date.parse(today)-Date.parse(section.dataset.checked)>=7*86400000)section.querySelector('.stale').hidden=false;
}
