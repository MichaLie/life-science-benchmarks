'use strict';

{
  const plots=$$('.graph-switch input');
  const weight=$('#weight-choice'), reference=$('#reference-choice');
  const lab=$('#lab-input'), message=$('#lab-message');
  const current=()=>$('.graph-switch input:checked + label + figure');
  const title=plot=>plot.querySelector('figcaption strong').textContent;
  const localScores=new Map();

  function draw(row,score) {
    row.querySelector('.value').textContent=score;
    row.querySelector('.track span').style.width=score;
  }

  // Subtract the printed hundredths of a percentage point, within one board.
  function difference(a,b,comparedWith='') {
    const delta=Math.round(parseFloat(a)*100)-Math.round(parseFloat(b)*100);
    const text=delta ? (Math.abs(delta)/100).toFixed(2)+' percentage point'+
      (Math.abs(delta)===100?'':'s')+(delta>0?' higher':' lower') : 'Same displayed score';
    return comparedWith ? text+(delta?' than ':' as ')+comparedWith : text;
  }

  function passes(score) {
    const count=Math.round(parseFloat(score)*70/100);
    return (count*100/70).toFixed(2)+'%'===score ? count : null;
  }

  function describe(name,score,plot) {
    if(plot.dataset.plot==='terminal-science') {
      const count=passes(score);
      if(count!==null)return name+' passed '+count+' of 70 tasks ('+score+')';
    }
    return name+' scored '+score;
  }

  function compare() {
    const plot=current(), scores=new Map();
    for(const row of plot.querySelectorAll('tbody tr')) {
      const name=row.dataset.model;
      row.classList.toggle('chosen',name===weight.value || name===reference.value);
      scores.set(name,row.querySelector('.value').textContent);
    }
    const a=scores.get(weight.value), b=scores.get(reference.value);
    const gap=document.createElement('strong');
    gap.textContent=difference(a,b);
    $('#model-gap').replaceChildren(gap,describe(weight.value,a,plot)+'. '+describe(reference.value,b,plot)+'.');
    updateLab();
  }

  function updateLab() {
    const plot=current(), row=plot.querySelector('tfoot');
    const valid=lab.validity.valid && lab.value!=='';
    row.hidden=!valid;
    lab.setAttribute('aria-invalid',String(!lab.validity.valid));
    if(valid) {
      localScores.set(plot.dataset.plot,lab.value);
      const score=lab.valueAsNumber.toFixed(2)+'%';
      draw(row,score);
      const other=Array.from(plot.querySelectorAll('tbody tr')).find(r=>r.dataset.model===reference.value);
      const gap=difference(score,other.querySelector('.value').textContent,reference.value);
      message.textContent=plot.dataset.plot==='terminal-science' && passes(score)===null
        ? 'Check the number of tasks and rounding. This percentage does not match a whole number of passes out of 70.'
        : 'Your run scored '+score+'. '+gap+'.';
    } else {
      localScores.delete(plot.dataset.plot);
      draw(row,'');
      message.textContent=lab.validity.valid?'':'Enter 0 to 100 with up to two decimal places.';
    }
  }
  lab.oninput=updateLab;
  $('#clear-lab').onclick=()=>{lab.value=''; updateLab(); lab.focus();};

  function choosePlot() {
    const plot=current();
    lab.labels[0].textContent='Your '+title(plot)+' score (%)';
    for(const note of $$('[data-for-plot]'))note.hidden=note.dataset.forPlot!==plot.dataset.plot;
    lab.value=localScores.get(plot.dataset.plot)||'';
    compare();
  }
  // Only public selection controls go into the URL. Keep the provider tab.
  function shareSelection() {
    const url=new URL(location.href);
    url.searchParams.set('plot',current().dataset.plot);
    url.searchParams.set('model',weight.value);
    url.searchParams.set('reference',reference.value);
    if(url.hash)url.hash='model-chart';
    try {history.replaceState(null,'',url)} catch {}
  }
  for(const radio of plots) {
    if(radio.value===safeQuery.get('plot'))radio.checked=true;
    radio.addEventListener('change',()=>{choosePlot(); shareSelection();});
  }
  for(const [select,key] of [[weight,'model'],[reference,'reference']]) {
    const options=Array.from(select.options);
    const choice=options.find(o=>o.value===safeQuery.get(key)) ||
      options.find(o=>matchesName(o.value,safeQuery.get('q')||''));
    if(choice)select.value=choice.value;
    select.onchange=()=>{compare(); shareSelection();};
  }
  choosePlot();
  window.addEventListener('pageshow',choosePlot);

  // A live check must find the entire selection, even models far down the
  // table. Reorder existing rows by name. Never insert remote markup.
  for(const plot of $$('.graph-switch figure')) {
    const body=plot.querySelector('tbody');
    const nodes=new Map(Array.from(body.rows,row=>[row.dataset.model,row]));
    const saved=Array.from(nodes,([name,row])=>({
      name,score:row.querySelector('.value').textContent,position:row.dataset.position
    }));
    const button=plot.querySelector('.check-chart'), restore=plot.querySelector('.restore-chart');
    const status=plot.querySelector('.plot-status'), source=plot.querySelector('.source-date');
    const original=source.textContent;
    const due=plot.querySelector('.chart-due');
    const overdue=Date.now()-Date.parse(plot.dataset.reviewed)>=7*86400000;
    due.hidden=!overdue;
    function render(rows,date) {
      for(const {name,score,position} of rows) {
        const row=nodes.get(name);
        draw(row,score);
        row.dataset.position=position;
        body.append(row);
      }
      source.textContent=date?'Live board '+valsDate(date):original;
      restore.hidden=!date;
      due.hidden=!!date || !overdue;
      if(plot===current())compare();
    }
    restore.onclick=()=>{
      render(saved);
      status.textContent='Showing saved scores.';
      button.focus();
    };
    button.onclick=async()=>{
      button.disabled=restore.disabled=true;
      status.textContent='Checking Vals AI…';
      try {
        const {date,rows}=await fetchVals(plot.dataset.plot,plot.dataset.updated);
        const found=rows.filter(r=>nodes.has(r.name));
        if(found.length!==saved.length || !found.every(r=>/^\d+\.\d{2}%$/.test(r.score)))throw new Error();
        const same=found.every((r,i)=>r.name===saved[i].name && r.score===saved[i].score);
        render(found,date);
        const now=new Date();
        status.textContent='Read '+valsDate(now)+' at '+now.toISOString().slice(11,16)+' UTC. '+
          (same?'All '+found.length+' scores match the saved graph.':'Updated comparison, pending review.');
      } catch {
        render(saved);
        status.textContent='Could not verify the full selection. Showing saved scores.';
      } finally {
        button.disabled=restore.disabled=false;
      }
    };
  }
}
