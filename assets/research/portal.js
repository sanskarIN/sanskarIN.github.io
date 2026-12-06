"use strict";
function primeGaps(n){if(!Number.isInteger(n)||n<2||n>100000)throw new RangeError("Choose an integer from 2 to 100,000.");const composite=new Uint8Array(n+1),primes=[],counts=new Map();for(let p=2;p<=n;p++){if(composite[p])continue;primes.push(p);if(p*p<=n)for(let q=p*p;q<=n;q+=p)composite[q]=1;}for(let i=1;i<primes.length;i++){const gap=primes[i]-primes[i-1];counts.set(gap,(counts.get(gap)||0)+1);}return {count:primes.length,gaps:[...counts].sort((a,b)=>a[0]-b[0])};}
function entropy(p){if(!Number.isFinite(p)||p<0||p>1)throw new RangeError("Choose a probability from 0 to 1.");return p===0||p===1?0:-p*Math.log2(p)-(1-p)*Math.log2(1-p);}
function rankRecord(record,query){const words=query.normalize("NFKC").toLowerCase().trim().split(/\s+/).filter(Boolean);const title=record.title.normalize("NFKC").toLowerCase(),body=record.text.normalize("NFKC").toLowerCase();let score=0;for(const word of words){if(title.includes(word))score+=4;else if(body.includes(word))score+=1;else return -1;}return score;}
function matchesRecord(record,filters){return (!filters.category||record.category.split(" ").includes(filters.category))&&(!filters.kind||record.kind===filters.kind)&&(!filters.status||record.status===filters.status)&&(!filters.year||record.date.slice(0,4)===filters.year)&&rankRecord(record,filters.q)>=0;}
function citation(record,format){const authors=record.authors.split("|").filter(Boolean),year=record.date.slice(0,4),link=record.doi?"https://doi.org/"+record.doi:record.url;const escapeBib=s=>s.replace(/\\/g,"\\textbackslash{}").replace(/[{}%&#_$^~]/g,c=>({"{" :"\\{","}":"\\}","%":"\\%","&":"\\&","#":"\\#","_":"\\_","$":"\\$","^":"\\textasciicircum{}","~":"\\textasciitilde{}"}[c]));if(format==="bibtex"){const key=(authors[0]||"record").replace(/[^A-Za-z0-9]/g,"").slice(0,24)+year;return "@misc{"+key+",\n  author = {"+authors.map(escapeBib).join(" and ")+"},\n  title = {"+escapeBib(record.title)+"},\n  year = {"+year+"},\n  url = {"+escapeBib(link)+"}"+(record.doi?",\n  doi = {"+escapeBib(record.doi)+"}":"")+"\n}";}if(format==="ieee")return authors.join(", ")+', "'+record.title+'", '+year+". [Online]. Available: "+link;if(format==="apa")return authors.join("; ")+" ("+year+"). "+record.title+". "+link;return authors.join("; ")+" ("+record.date+"). "+record.title+". "+link;}
if (typeof module !== "undefined") module.exports = { primeGaps, entropy, rankRecord, matchesRecord, citation };
if (typeof document !== "undefined") {
  for(const panel of document.querySelectorAll("[data-rp-citation]")){
    const controls=panel.querySelector("[data-rp-citation-controls]"),format=panel.querySelector("[data-rp-citation-format]"),output=panel.querySelector("[data-rp-citation-output]"),status=panel.querySelector("[data-rp-citation-status]");
    const refresh=()=>{output.value=citation(panel.dataset,format.value);status.textContent="";};
    format.addEventListener("change",refresh);
    panel.querySelector("[data-rp-citation-copy]").addEventListener("click",async()=>{try{await navigator.clipboard.writeText(output.value);status.textContent="Citation copied.";}catch{output.focus();output.select();status.textContent="Citation selected; copy it manually.";}});
    refresh();controls.hidden=false;
  }
  for (const panel of document.querySelectorAll("[data-rp-catalog]")) {
    const form=panel.querySelector("[data-rp-filters]");
    if (!form) continue;
    const list=panel.querySelector("[data-rp-items]"),items=Array.from(list.children),count=panel.querySelector("[data-rp-count]"),empty=panel.querySelector("[data-rp-empty]");
    function apply(){
      const filters=Object.fromEntries(new FormData(form));
      const sorted=items.map((node,index)=>({node,index,record:node.dataset,score:rankRecord(node.dataset,filters.q)}));
      sorted.sort((a,b)=>filters.sort==="title"?a.record.title.localeCompare(b.record.title):filters.sort==="newest"?b.record.date.localeCompare(a.record.date)||a.index-b.index:b.score-a.score||a.index-b.index);
      let visible=0;
      for(const item of sorted){item.node.hidden=!matchesRecord(item.record,filters);if(!item.node.hidden)visible++;list.append(item.node);}
      count.textContent=visible+" matching public record"+(visible===1?"":"s");empty.hidden=visible!==0;
    }
    form.addEventListener("submit",event=>{event.preventDefault();apply();});
    form.addEventListener("input",apply);
    form.addEventListener("reset",()=>queueMicrotask(apply));
    form.hidden=false;apply();
  }
  const ns="http://www.w3.org/2000/svg";
  function svgNode(tag,attrs){const node=document.createElementNS(ns,tag);for(const [key,value] of Object.entries(attrs))node.setAttribute(key,String(value));return node;}
  function render(panel,rows,label,unit,summary){
    const body=panel.querySelector("tbody"),svg=panel.querySelector("[data-rp-svg]"),figure=panel.querySelector("[data-rp-chart]");
    body.replaceChildren();svg.replaceChildren();
    panel.querySelector("[data-rp-column]").textContent=label;panel.querySelector("[data-rp-unit]").textContent=unit;
    panel.querySelector("[data-rp-chart-label]").textContent=label+" versus "+unit+" — values computed locally; see table for exact values.";
    panel.querySelector("[data-rp-output]").textContent=summary;
    for(const [x,y] of rows){const tr=document.createElement("tr"),a=document.createElement("th"),b=document.createElement("td");a.scope="row";a.textContent=String(x);b.textContent=String(y);tr.append(a,b);body.append(tr);}
    const maximum=Math.max(1,...rows.map(row=>row[1])),w=560/Math.max(1,rows.length);
    svg.append(svgNode("line",{x1:48,y1:180,x2:620,y2:180,stroke:"currentColor"}));
    for(let i=0;i<rows.length;i++){const [x,y]=rows[i],h=145*y/maximum;svg.append(svgNode("rect",{x:50+i*w,y:180-h,width:Math.max(1,w-2),height:h,fill:"currentColor"}));if(rows.length<=16||i%Math.ceil(rows.length/12)===0){const t=svgNode("text",{x:50+i*w+w/2,y:200,"text-anchor":"middle"});t.textContent=String(x);svg.append(t);}}
    const top=svgNode("text",{x:44,y:35,"text-anchor":"end"});top.textContent=String(maximum);svg.append(top);
    figure.hidden=rows.length===0;panel.querySelector("[data-rp-table]").hidden=rows.length===0;
  }
  for(const panel of document.querySelectorAll("[data-rp-experiment]")){
    const form=panel.querySelector("[data-rp-run]");
    form.addEventListener("submit",event=>{event.preventDefault();const input=form.elements.namedItem("value"),value=input.valueAsNumber;try{if(panel.dataset.rpExperiment==="prime"){const result=primeGaps(value);render(panel,result.gaps,"Gap","Frequency",result.count+" primes; "+Math.max(0,result.count-1)+" consecutive gaps through "+value+".");}else{const h=entropy(value);const rows=Array.from({length:11},(_,i)=>[i/10,Number(entropy(i/10).toFixed(6))]);render(panel,rows,"Probability","Entropy (bits)","H("+value+") = "+h.toFixed(8)+" bits. Chart samples probabilities in steps of 0.1.");}}catch(error){panel.querySelector("[data-rp-output]").textContent=error.message;panel.querySelector("[data-rp-chart]").hidden=true;panel.querySelector("[data-rp-table]").hidden=true;}});
    form.hidden=false;
  }
}
