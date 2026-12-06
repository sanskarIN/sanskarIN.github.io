const {test}=require("node:test");
const assert=require("node:assert/strict");
const {primeGaps,entropy,rankRecord,matchesRecord}=require("../../../assets/research/portal.js");
test("inclusive prime bound and exact gaps",()=>assert.deepEqual(primeGaps(10),{count:4,gaps:[[1,1],[2,2]]}));
test("lower bound",()=>assert.deepEqual(primeGaps(2),{count:1,gaps:[]}));
test("maximum and frequency invariant",()=>{const v=primeGaps(100000);assert.equal(v.count,9592);assert.equal(v.gaps.reduce((a,b)=>a+b[1],0),9591);});
test("reject invalid bounds",()=>{for(const n of [1,100001,2.5,NaN])assert.throws(()=>primeGaps(n),RangeError);});
test("entropy endpoints, symmetry and maximum",()=>{assert.equal(entropy(0),0);assert.equal(entropy(1),0);assert.equal(entropy(.5),1);assert.ok(Math.abs(entropy(.2)-entropy(.8))<1e-12);});
test("invalid probability",()=>{for(const n of [-1,2,NaN,Infinity])assert.throws(()=>entropy(n),RangeError);});
const record={title:"Prime gaps",text:"finite wheel",category:"mathematics scientific-computing",status:"Active",kind:"project",date:"2026-12-06"};
test("all tokens required, title boost",()=>{assert.equal(rankRecord(record," PRIME wheel "),5);assert.equal(rankRecord(record,"missing"),-1);});
test("combined filters and undated records",()=>{const f={category:"mathematics",status:"Active",kind:"project",year:"2026",q:"prime"};assert.ok(matchesRecord(record,f));assert.ok(!matchesRecord({...record,date:""},f));assert.ok(!matchesRecord(record,{...f,category:"physics"}));});

const {citation}=require("../../../assets/research/portal.js");
test("citation formats use only supplied metadata",()=>{const item={authors:"Example Author",title:"Example title",date:"2026-01-01",url:"https://example.org/example",doi:""};assert.match(citation(item,"bibtex"),/year = \{2026\}/);assert.match(citation(item,"apa"),/\(2026\)/);assert.match(citation(item,"ieee"),/\[Online\]/);assert.match(citation(item,"text"),/2026-01-01/);assert.doesNotMatch(citation(item,"bibtex"),/doi =/);});
test("supplied DOI is used when present",()=>{const item={authors:"Example Author",title:"Example title",date:"2026-01-01",url:"https://example.org/example",doi:"10.1234/example"};assert.match(citation(item,"apa"),/https:\/\/doi.org\/10.1234\/example/);});

const {wheelGaps,logisticTrajectory,experimentCsv,readFilters,serializeFilters}=require("../../../assets/research/portal.js");
test("wheel of 2 contains its wrap-around gap",()=>assert.deepEqual(wheelGaps(1),{modulus:2,totient:1,total:2,gaps:[[2,1]]}));
test("wheel modulo 30 has the expected distribution",()=>assert.deepEqual(wheelGaps(3).gaps,[[2,3],[4,3],[6,2]]));
test("wheel invariants for every allowed primorial",()=>{for(let k=1;k<=6;k++){const w=wheelGaps(k);assert.equal(w.gaps.reduce((s,[g,c])=>s+g*c,0),w.modulus);assert.equal(w.gaps.reduce((s,[g,c])=>s+c,0),w.totient);}assert.equal(wheelGaps(6).totient,5760);});
test("wheel rejects unbounded input",()=>{for(const k of [0,7,1.5,NaN])assert.throws(()=>wheelGaps(k),RangeError);});
test("logistic fixed point and exact special trajectory",()=>{assert.deepEqual(logisticTrajectory(4,.5,3),[[0,.5],[1,1],[2,0],[3,0]]);assert.ok(logisticTrajectory(2,.5,250).every(row=>row[1]===.5));});
test("logistic bounded state and step count",()=>{const rows=logisticTrajectory(3.99,.2,250);assert.equal(rows.length,251);assert.ok(rows.every(row=>row[1]>=0&&row[1]<=1));});
test("logistic rejects invalid inputs",()=>{for(const args of [[5,.2,1],[2,-1,1],[2,.2,251],[2,.2,1.2],[NaN,.2,1]])assert.throws(()=>logisticTrajectory(...args),RangeError);});
test("CSV header and quote escaping",()=>assert.equal(experimentCsv('a"b','c',[[1,2]]),'"a""b","c"\r\n"1","2"\r\n'));
test("search filters serialize and ignore unknown keys",()=>{const query=serializeFilters({q:"prime gap",project:"primedynamics",sort:"relevance"});assert.deepEqual(readFilters("?"+query+"&unknown=x"),{q:"prime gap",project:"primedynamics"});});
test("project filter matches explicitly associated records",()=>{const f={q:"prime",project:"primedynamics"};assert.ok(matchesRecord({...record,project:"primedynamics"},f));assert.ok(!matchesRecord({...record,project:"complexitydynamics"},f));});

test("publication type search is case insensitive and excludes untyped records",()=>{const f={q:"prime",publication:" PREPRINT "};assert.ok(matchesRecord({...record,publication:"Preprint"},f));assert.ok(!matchesRecord({...record,publication:"Technical report"},f));assert.ok(!matchesRecord(record,f));});
test("publication filter survives shareable URL",()=>assert.deepEqual(readFilters("?"+serializeFilters({publication:"Technical report"})),{publication:"Technical report"}));
