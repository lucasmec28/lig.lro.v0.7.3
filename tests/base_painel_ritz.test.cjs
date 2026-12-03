// Placa de Kirchhoff simplesmente apoiada nas quatro bordas, sob pressão uniforme.
// A base senoidal é admissível e diagonaliza a energia de flexão.
// Controle local da formulação. Não representa a ligação W completa.
const {test}=require("node:test");
const assert=require("node:assert/strict");
function centro(a,b,t,E,nu,q,last){
  const D=E*t**3/(12*(1-nu**2));
  let w=0,mx=0,my=0;
  for(let m=1;m<=last;m+=2)for(let n=1;n<=last;n+=2){
    const kx=m*Math.PI/a,ky=n*Math.PI/b;
    const load=16*q/(Math.PI**2*m*n);
    const coeff=load/(D*(kx*kx+ky*ky)**2);
    const shape=Math.sin(m*Math.PI/2)*Math.sin(n*Math.PI/2);
    w+=coeff*shape;
    mx+=D*(kx*kx+nu*ky*ky)*coeff*shape;
    my+=D*(ky*ky+nu*kx*kx)*coeff*shape;
  }
  return {w,mx,my,beta:6*Math.max(mx,my)/(q*b*b),alpha:w*E*t**3/(q*b**4)};
}
test("Rayleigh–Ritz com base de Navier contra Roark 4ª ed., tabela X, caso 36",()=>{
  for(const [aspect,beta,alpha] of [[1,.2874,.0444],[2,.6102,.1110]]){
    const solve=p=>centro(200*aspect,200,12,200000,.3,2,p);
    const low=solve(11),medium=solve(31),high=solve(61);
    assert.ok(Math.abs(medium.beta-high.beta)<Math.abs(low.beta-medium.beta));
    assert.ok(Math.abs(high.beta-beta)<.0003);
    assert.ok(Math.abs(high.alpha/alpha-1)<.005);
    assert.ok(Math.abs(medium.beta-high.beta)<.0001);
    console.log("a/b",aspect,"β para ordens 11/31/61",[low,medium,high].map(v=>v.beta.toFixed(6)).join(" / "));
  }
});
