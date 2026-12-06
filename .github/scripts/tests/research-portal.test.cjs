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
