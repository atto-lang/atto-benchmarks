// Research prototype; NOT normative or guest evidence.
// Correctness-first evaluation of actor runtimes and resource management; nearest-rank percentile reporting
// atto-benchmarks#16 owns the constrained benchmark protocol. This adds a source-free arithmetic pilot for reporting latency distributions, not a new harness or real Atto performance results.
// Run: node research/2026-12/tail-latency-summary.mjs
function test(){
 const assert=(v,m)=>{if(!v)throw Error(m)};
 function summarize(samples){
  if(!Array.isArray(samples)||samples.length===0||samples.some(v=>typeof v!=="bigint"||v<0n))throw Error("invalid integer nanoseconds");
  const s=[...samples].sort((a,b)=>a<b?-1:a>b?1:0);
  const quantile=p=>s[Math.ceil(p*s.length/1000)-1].toString();
  return {count:s.length,min:s[0].toString(),p50:quantile(500),p95:quantile(950),p99:quantile(990),p999:quantile(999),max:s[s.length-1].toString(),p999_resolution:s.length>=1000?"at_least_1000_samples":"insufficient_rank_resolution"};
 }
 let cases=0;for(let n=1;n<=1001;n++){const s=Array.from({length:n},(_,i)=>BigInt(n-i));const o=summarize(s);
 assert(o.p50===String(Math.ceil(n/2))&&o.p99===String(Math.ceil(99*n/100))&&o.p999===String(Math.ceil(999*n/1000)),"rank");
 assert(o.p999_resolution===(n>=1000?"at_least_1000_samples":"insufficient_rank_resolution"),"coverage");cases++}
 assert(summarize([1n,1n,100n]).p99==="100","tail");
 for(const s of [[],[-1n],[NaN],[1]]){let reject=false;try{summarize(s)}catch{reject=true}assert(reject,"invalid sample")}
 return {cases,scope:"synthetic integer nanoseconds, not benchmark measurements or confidence intervals"};
}
console.log(JSON.stringify(test()));
