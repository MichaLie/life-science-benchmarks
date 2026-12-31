'use strict';

// Each check reads one published, human-visible table. Never request a URL
// taken from a query string, or copy a remote element into the live document.
const valsBoards = {
  'terminal-science': ['terminal-bench-science','Terminal-Bench-Science',/70 tasks from upstream v0\.1\.0/],
  science: ['science_index','Vals Science Index',/even weighting of three benchmarks.*BioMysteryBench.*MysteryMechanism.*Terminal-Bench-Science/],
  investigation: ['biomysterybench','BioMysteryBench',/Terminus 2 agent harness/]
};
function readVals(html, title, method, earliest) {
  const check = valid => { if (!valid) throw new Error('Unrecognised results'); };
  // A detached template keeps images, embedded frames and scripts inert.
  const template=document.createElement('template');
  template.innerHTML=html;
  const doc=template.content;
  const text=el=>el.textContent.trim().replace(/\s+/g,' ');
  check(text(doc.querySelector('h1'))===title);
  check(text(doc.querySelector('#benchmark-leaderboard-title'))===title+' leaderboard');
  const paragraphs=Array.from(doc.querySelectorAll('p'),text);
  check(paragraphs.some(p=>method.test(p)));
  const dates=paragraphs.filter(t=>/^Updated \d/.test(t));
  check(dates.length===1 && !doc.textContent.includes('Archived Benchmark'));
  const [,m,d,y]=dates[0].match(/^Updated (\d{1,2})\/(\d{1,2})\/(\d{4})$/);
  const iso=[y,m.padStart(2,'0'),d.padStart(2,'0')].join('-');
  const date=new Date(iso);
  check(date.toISOString().startsWith(iso) && iso>=earliest && date<=new Date());
  const tables=doc.querySelectorAll('table[aria-labelledby="benchmark-leaderboard-title"]');
  check(tables.length===1);
  const table=tables[0];
  const science=title==='Terminal-Bench-Science';
  const columns=science?['Rank','Model','Harness','Score']:['Rank','Model','Accuracy'];
  const header=Array.from(table.tHead.rows[0].cells,text);
  check(columns.every((name,i)=>header[i]===name) && table.tBodies.length===1);
  const seen=new Set(), rows=[];
  for(const row of table.tBodies[0].rows) {
    const cells=Array.from(row.cells,text);
    const name=cells[1], score=cells[columns.length-1];
    check(cells.length===header.length && cells[0]===String(rows.length+1));
    check(!science || cells[2]==='Mini-SWE-agent');
    check(name && name.length<=120 && !seen.has(name) && !/[<>\u202a-\u202e\u2066-\u2069]/.test(name));
    check(/^\d{1,3}(?:\.\d+)?%$/.test(score));
    const value=Number(score.slice(0,-1));
    check(value <= (rows.at(-1)?.value ?? 100));
    seen.add(name);
    rows.push({name,score,value});
  }
  check(rows.length>=3);
  // Do not truncate a tie at the edge of the preview.
  return {date,rows:rows.filter(r=>r.value>=rows[2].value)};
}

function liveTable(title,rows) {
  const table=document.createElement('table');
  table.setAttribute('aria-label','Vals AI live check · '+title);
  const add=(parent,tag,label)=>{
    const cell=document.createElement(tag);
    cell.textContent=label;
    parent.append(cell);
    return cell;
  };
  const header=table.createTHead().insertRow();
  for(const name of ['Model','Score'])add(header,'th',name).scope='col';
  const body=table.createTBody();
  for(const {name,score,value} of rows) {
    const row=body.insertRow();
    add(row,'th',name).scope='row';
    if(value===rows[0].value) {
      row.className='leading';
      row.cells[0].append(' ');
      add(row.cells[0],'span',value===rows[1].value?'Tied first':'First').className='rank';
    }
    add(row,'td',score);
  }
  return table;
}

for(const panel of document.querySelectorAll('.live[data-board]')) {
  const button=panel.querySelector('button'), status=panel.querySelector('[role=status]');
  const output=panel.querySelector('.live-table'), link=panel.querySelector('a');
  const [path,title,method]=valsBoards[panel.dataset.board];
  const saved=Array.from(panel.parentElement.querySelectorAll(':scope > table tbody tr, :scope > .report table tbody tr'),
    row=>[row.cells[0].firstChild.textContent.trim(),row.cells[row.cells.length-1].textContent]);
  button.onclick=async()=>{
    const controller=new AbortController();
    const timer=setTimeout(()=>controller.abort(),10000);
    button.disabled=true;
    status.textContent='Checking Vals AI…';
    output.replaceChildren();
    link.hidden=true;
    try {
      const response=await fetch('https://www.vals.ai/benchmarks/'+path,{
        cache:'no-store',credentials:'omit',referrerPolicy:'no-referrer',redirect:'error',signal:controller.signal
      });
      if(!response.ok || !response.headers.get('content-type')?.startsWith('text/html'))throw new Error();
      const {date,rows}=readVals(await response.text(),title,method,panel.dataset.updated);
      const format=d=>d.toLocaleDateString('en-GB',{day:'numeric',month:'short',year:'numeric',timeZone:'UTC'});
      const now=new Date();
      const setup=panel.dataset.board==='terminal-science'?' · Mini-SWE-agent':'';
      const unchanged=rows.every(({name,score},i)=>saved[i]?.[0]===name && saved[i][1]===score);
      const table=liveTable(title,rows);
      if(unchanged) {
        const detail=document.createElement('details'), summary=document.createElement('summary');
        summary.textContent='View live rows';
        detail.append(summary,table);
        output.append(detail);
      } else output.append(table);
      status.textContent='Vals AI · board dated '+format(date)+setup+'. Read '+format(now)+' at '+
        now.toISOString().slice(11,16)+' UTC. '+(unchanged?
        'The first '+rows.length+' names and scores match the saved table.':'Latest rows from the publisher, pending review.');
    } catch {
      status.textContent='Could not verify the live table. The dated comparison is still available.';
    } finally {
      clearTimeout(timer);
      button.disabled=false;
      link.hidden=false;
    }
  };
}
