// Self-test: extract the pricing core and check vs QuantLib benchmarks.
const SQRT2PI=Math.sqrt(2*Math.PI);
function erf(x){const s=x<0?-1:1;x=Math.abs(x);const t=1/(1+0.3275911*x);
const y=1-(((((1.061405429*t-1.453152027)*t)+1.421413741)*t-0.284496736)*t+0.254829592)*t*Math.exp(-x*x);return s*y;}
const N=x=>0.5*(1+erf(x/Math.SQRT2)), n=x=>Math.exp(-0.5*x*x)/SQRT2PI;
function d1d2(o){const vt=o.vol*Math.sqrt(o.T);const d1=(Math.log(o.S/o.K)+(o.r-o.q+0.5*o.vol*o.vol)*o.T)/vt;return[d1,d1-vt,vt];}
function blackScholes(o){if(o.T<=0||o.vol<=0)return Math.max(o.cp*(o.S-o.K),0);const[d1,d2]=d1d2(o),disc=Math.exp(-o.r*o.T),div=Math.exp(-o.q*o.T);
return o.cp>0?o.S*div*N(d1)-o.K*disc*N(d2):o.K*disc*N(-d2)-o.S*div*N(-d1);}
function greeks(o){const[d1,d2]=d1d2(o),disc=Math.exp(-o.r*o.T),div=Math.exp(-o.q*o.T),rt=Math.sqrt(o.T);
const delta=o.cp*div*N(o.cp*d1),gamma=div*n(d1)/(o.S*o.vol*rt),vega=o.S*div*n(d1)*rt;
const theta=-o.S*div*n(d1)*o.vol/(2*rt)-o.cp*o.r*o.K*disc*N(o.cp*d2)+o.cp*o.q*o.S*div*N(o.cp*d1);
const rho=o.cp*o.K*o.T*disc*N(o.cp*d2);return{delta,gamma,vega:vega/100,theta:theta/365,rho:rho/100};}
function ppratt(z,n){const c=z>=0?1:-1;const e=Math.pow(z/(n+1/3+0.1/(n+1)),2)*(n+1/6);return 0.5+c*0.5*Math.sqrt(1-Math.exp(-e));}
function binomial(o,steps,method){let nS=steps,dt=o.T/nS,disc=Math.exp(-o.r*dt),growth=Math.exp((o.r-o.q)*dt),u,d,p;
if(method==="crr"){u=Math.exp(o.vol*Math.sqrt(dt));d=1/u;p=(growth-d)/(u-d);}
else if(method==="jr"){const m=(o.r-o.q-0.5*o.vol*o.vol)*dt,s=o.vol*Math.sqrt(dt);u=Math.exp(m+s);d=Math.exp(m-s);p=0.5;}
else{if(nS%2===0){nS+=1;dt=o.T/nS;disc=Math.exp(-o.r*dt);growth=Math.exp((o.r-o.q)*dt);}const[d1,d2]=d1d2(o);p=ppratt(d2,nS);const pp=ppratt(d1,nS);u=growth*pp/p;d=(growth-p*u)/(1-p);}
const berm=new Set();if(o.style==="bermudan")o.exTimes.forEach(t=>berm.add(Math.round(t/dt)));
const V=new Float64Array(nS+1),S=new Float64Array(nS+1);
for(let j=0;j<=nS;j++){S[j]=o.S*Math.pow(u,j)*Math.pow(d,nS-j);V[j]=Math.max(o.cp*(S[j]-o.K),0);}
for(let step=nS-1;step>=0;step--){const ex=o.style==="american"||(o.style==="bermudan"&&berm.has(step));
for(let j=0;j<=step;j++){V[j]=disc*(p*V[j+1]+(1-p)*V[j]);if(ex){const s=o.S*Math.pow(u,j)*Math.pow(d,step-j);V[j]=Math.max(V[j],Math.max(o.cp*(s-o.K),0));}}}
return V[0];}
function thomas(a,b,c,d){const m=d.length,cp=new Float64Array(m),dp=new Float64Array(m),x=new Float64Array(m);
cp[0]=c[0]/b[0];dp[0]=d[0]/b[0];for(let i=1;i<m;i++){const den=b[i]-a[i]*cp[i-1];cp[i]=c[i]/den;dp[i]=(d[i]-a[i]*dp[i-1])/den;}
x[m-1]=dp[m-1];for(let i=m-2;i>=0;i--)x[i]=dp[i]-cp[i]*x[i+1];return x;}
function crankNicolson(o,sSteps=300,tSteps=260){const K=o.K,sig=o.vol,r=o.r,q=o.q,T=o.T;
const sMax=Math.max(o.S,K)*4,ds=sMax/sSteps,dt=T/tSteps;const S=new Float64Array(sSteps+1);for(let i=0;i<=sSteps;i++)S[i]=i*ds;
let V=new Float64Array(sSteps+1),intr=new Float64Array(sSteps+1);for(let i=0;i<=sSteps;i++){V[i]=Math.max(o.cp*(S[i]-K),0);intr[i]=V[i];}
const m=sSteps-1;const a=new Float64Array(m),b=new Float64Array(m),c=new Float64Array(m),sub=new Float64Array(m),dia=new Float64Array(m),sup=new Float64Array(m);
for(let k=0;k<m;k++){const i=k+1;a[k]=0.25*dt*(sig*sig*i*i-(r-q)*i);b[k]=-0.5*dt*(sig*sig*i*i+r);c[k]=0.25*dt*(sig*sig*i*i+(r-q)*i);sub[k]=-a[k];dia[k]=1-b[k];sup[k]=-c[k];}
const amer=o.style==="american";
for(let tn=tSteps-1;tn>=0;tn--){const tau=T-tn*dt;let low,high;if(o.cp>0){low=0;high=sMax*Math.exp(-q*tau)-K*Math.exp(-r*tau);}else{low=K*Math.exp(-r*tau);high=0;}
const rhs=new Float64Array(m);for(let k=0;k<m;k++){const i=k+1;rhs[k]=a[k]*V[i-1]+(1+b[k])*V[i]+c[k]*V[i+1];}rhs[0]+=a[0]*low;rhs[m-1]+=c[m-1]*high;
let inner=thomas(sub,dia,sup,rhs);
if(amer){const w=1.5;const x=new Float64Array(m);for(let k=0;k<m;k++)x[k]=Math.max(inner[k],intr[k+1]);
for(let it=0;it<40;it++){let err=0;for(let k=0;k<m;k++){const left=k>0?sub[k]*x[k-1]:0,right=k<m-1?sup[k]*x[k+1]:0;const gs=(rhs[k]-left-right)/dia[k];const cand=Math.max(x[k]+w*(gs-x[k]),intr[k+1]);err=Math.max(err,Math.abs(cand-x[k]));x[k]=cand;}if(err<1e-7)break;}inner=x;}
const nv=new Float64Array(sSteps+1);nv[0]=low;nv[sSteps]=high;for(let k=0;k<m;k++)nv[k+1]=amer?Math.max(inner[k],intr[k+1]):inner[k];V=nv;}
const idx=Math.min(sSteps-1,Math.floor(o.S/ds)),f=(o.S-S[idx])/ds;return V[idx]*(1-f)+V[idx+1]*f;}
function mulberry32(a){return function(){a|=0;a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296;};}
function monteCarlo(o,paths,seed,antithetic){const rnd=mulberry32(seed),drift=(o.r-o.q-0.5*o.vol*o.vol)*o.T,diff=o.vol*Math.sqrt(o.T),disc=Math.exp(-o.r*o.T);let sum=0,sum2=0,cnt=0;
const draw=()=>{let u1=rnd(),u2=rnd();if(u1<1e-12)u1=1e-12;return Math.sqrt(-2*Math.log(u1))*Math.cos(2*Math.PI*u2);};
const payoff=z=>disc*Math.max(o.cp*(o.S*Math.exp(drift+diff*z)-o.K),0);
for(let i=0;i<paths;i++){const z=draw();const v=antithetic?0.5*(payoff(z)+payoff(-z)):payoff(z);sum+=v;sum2+=v*v;cnt++;}
const mean=sum/cnt,varr=Math.max(sum2/cnt-mean*mean,0);return{price:mean,se:Math.sqrt(varr/cnt)};}

const euro={cp:-1,style:"european",S:36,K:40,T:1,vol:0.20,r:0.06,q:0,exTimes:[]};
const amer={...euro,style:"american"};
let ok=true;
function check(name,val,expect,tol){const d=Math.abs(val-expect);const pass=d<=tol;if(!pass)ok=false;
  console.log(`${pass?"PASS":"FAIL"}  ${name.padEnd(18)} ${val.toFixed(6)}  (target ${expect} ±${tol})`);}
check("BS put", blackScholes(euro), 3.844308, 1e-5);
check("CRR euro", binomial(euro,260,"crr"), 3.844308, 3e-3);
check("JR euro", binomial(euro,260,"jr"), 3.844308, 3e-3);
check("LR euro", binomial(euro,260,"lr"), 3.844308, 5e-4);
check("CN euro", crankNicolson(euro), 3.844308, 1.5e-3);
const mcCrude=monteCarlo(euro,20000,12345,false), mcAnti=monteCarlo(euro,20000,12345,true);
check("MC crude euro", mcCrude.price, 3.844308, 6e-2);
check("MC antithetic euro", mcAnti.price, 3.844308, 3e-2);
if(mcAnti.se<mcCrude.se){ console.log(`PASS  variance-reduction   antithetic SE ${mcAnti.se.toFixed(4)} < crude SE ${mcCrude.se.toFixed(4)}`); }
else { ok=false; console.log(`FAIL  variance-reduction   antithetic SE ${mcAnti.se.toFixed(4)} !< crude SE ${mcCrude.se.toFixed(4)}`); }
check("CRR amer", binomial(amer,260,"crr"), 4.486, 6e-3);
check("LR amer", binomial(amer,260,"lr"), 4.486, 6e-3);
check("CN amer", crankNicolson(amer), 4.486, 1.2e-2);
const g=greeks(euro);
console.log("Greeks: delta",g.delta.toFixed(4),"gamma",g.gamma.toFixed(4),"vega",g.vega.toFixed(4),"theta",g.theta.toFixed(4),"rho",g.rho.toFixed(4));
console.log(ok?"\nALL JS CHECKS PASS":"\nSOME CHECKS FAILED");
process.exit(ok?0:1);

console.log("\n--- CN grid convergence (euro target 3.844308, amer ~4.486) ---");
for(const g of [120,160,200,260,300]){
  console.log(`grid ${g}: euro=${crankNicolson(euro,g,g).toFixed(6)}  amer=${crankNicolson(amer,g,g).toFixed(6)}`);
}
