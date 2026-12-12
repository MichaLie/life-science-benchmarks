// Print the original paired readings, with the discussion notes on a separate page.
const {chromium}=require('playwright');
const path=require('node:path');
const fs=require('node:fs');
const {pathToFileURL}=require('node:url');
const root=path.resolve(__dirname,'..');
const catalogue=require('../docs/catalog.json');
(async()=>{
  const browser=await chromium.launch();
  try{
    const page=await browser.newPage();
    await page.route(/https?:\/\//,route=>route.abort());
    const sheets=[];
    for(const pair of catalogue.comparisons){
      await page.goto(pathToFileURL(path.join(root,'docs','compare',pair.slug+'.html')).href);
      sheets.push(await page.locator('.comparison').evaluate(card=>{
        const copy=card.cloneNode(true);
        copy.querySelectorAll('details,.extended,.trail>a').forEach(el=>el.remove());
        return copy.outerHTML;
      }));
    }
    await page.evaluate(({sheets,catalogue})=>{
      document.title=catalogue.title+' · Paired readings · '+catalogue.version;
      document.querySelectorAll('header,.skip,footer').forEach(x=>x.remove());
      const main=document.querySelector('main');
      main.innerHTML=sheets.join('');
      function put(parent,tag,kind,text){
        const el=document.createElement(tag);el.className=kind;el.textContent=text;parent.append(el);return el;
      }
      main.querySelectorAll('.comparison').forEach((el,i)=>{
        const title=el.querySelector('.eyebrow');
        title.textContent=String(i+1).padStart(2,'0')+'  /  '+title.textContent;
      });
      const notes=put(main,'article','sheet instructor','');
      put(notes,'div','eyebrow','Life Science Benchmarks  /  Facilitator notes');
      put(notes,'h1','','What to listen for');
      put(notes,'p','intro','Give each pair five minutes. Ask them to defend one claim and name one observation that would change their mind.');
      catalogue.comparisons.forEach((item,i)=>{
        const el=put(notes,'section','','');
        put(el,'h2','',String(i+1).padStart(2,'0')+'  /  '+item.topic);
        put(el,'p','',item.facilitator);
      });
      put(notes,'p','print-credit',main.querySelector('.print-credit').textContent);
    },{sheets,catalogue});
    await page.addStyleTag({content:`
      @media print{
        .comparison{break-after:page}
        .sheet{background:white}
        .instructor h1{margin-bottom:13px}
        .instructor section{margin-top:20px;padding-top:12px;border-top:1px solid var(--line);break-inside:avoid}
        .instructor h2{color:var(--green);font-size:21px;margin:0 0 6px}
        .instructor p{font:17px/1.45 var(--serif)}
        .instructor .intro{font-size:19px}
        .instructor .print-credit{font:11.5px/1.4 var(--sans);margin-top:22px}
      }`});
    if(await page.locator('a:not([href^="https://"])').count())throw Error('Local link in workshop');
    const pdf=await page.pdf({format:'A4',preferCSSPageSize:true,printBackground:true,tagged:true});
    const count=(pdf.toString('latin1').match(/\/Type\s*\/Page\b/g)||[]).length;
    if(count!==sheets.length+1)throw Error('Unexpected page count '+count);
    fs.mkdirSync(path.join(root,'workshop'),{recursive:true});
    fs.writeFileSync(path.join(root,'workshop','paired-readings.pdf'),pdf);
    console.log(count+' A4 pages including the facilitator notes.');
  }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
