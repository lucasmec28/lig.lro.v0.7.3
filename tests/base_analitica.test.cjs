// node --test tests/base_analitica.test.cjs
const {test} = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const html = fs.readFileSync(path.join(__dirname, "../preview/placa_base_analitica.html"), "utf8");
const api = vm.runInNewContext(html.match(/<script id="motor">([\s\S]+?)<\/script>/)[1] + ";BaseAnalitica");
const calc = data => api.calculate({...api.sample, ...data});
function near(actual, expected, tolerance=1e-7) {
  assert.ok(Math.abs(actual-expected) <= tolerance, actual+" ≠ "+expected);
}
function checkBalance(p,r){
  const sum=fn=>r.rods.reduce((a,b)=>a+fn(b),0);
  near(r.Cg+sum(a=>a.C-a.T),p.N);
  near(sum(a=>a.vx),p.Vx);near(sum(a=>a.vy),p.Vy);
  near(sum(a=>(a.x*a.vy-a.y*a.vx)/1000),p.Mz);
  for(const residual of r.residual)near(residual,0);
}
for(const [N,n,pct,q,T,I] of [
  [84,4,36.36,8.377,51.789,.824],[84,6,39.09,7.853,45.568,.587],[84,8,41.81,7.486,39.790,.434],
  [-84,4,18.03,8.385,94.396,2.377],[-84,6,23.61,7.691,76.590,1.531],[-84,8,26.96,6.989,63.359,1.040]
]){
  test("§17.1 com N="+N+" kN e "+n+" hastes",()=>{
    const p={...api.sample,N,n},r=calc(p);
    near(r.pct,pct,.0051);near(r.qmax,q,.00051);near(r.rods[0].T,T,.00051);near(r.Imax,I,.00051);
    checkBalance(p,r);
  });
}
for(const [n,C,T,q] of [[4,250.11,69.06,9.00],[6,256,48,8],[8,260.59,37.15,7.41]]){
  test("§17 uniaxial, fileiras transversais e "+n+" hastes",()=>{
    const r=calc({n,N:112,Mx:73.1733,My:0,layout:1});
    near(r.qmax,q,.0051);near(r.Cg,C,.0051);near(r.rods[0].T,T,.0051);
  });
}
test("§17.2, quatro raízes externas e resistência",()=>{
  const r=calc({});
  [[38.121,2.511],[94.450,5.525],[-50.311,-3.371],[-22.549,-1.511]].forEach(([V,M],i)=>{
    near(r.wings[i].V,V,.00051);near(r.wings[i].M,M,.00051);
  });
  near(r.wings[1].sigma,230.2,.05);near(r.Iroot,1.013,.00051);
});
test("contato integral, solução clássica N/A + M/W",()=>{
  const p={...api.sample,N:650,Mx:10,My:5},r=calc(p);
  near(r.qmax,p.N*1000/(p.B*p.L)+6e6*(p.Mx/(p.B*p.L**2)+p.My/(p.L*p.B**2)));
  near(r.pct,100);near(Math.max(...r.rods.map(a=>a.T)),0);checkBalance(p,r);
});
test("levantamento integral, tração individual pelo equilíbrio do grupo",()=>{
  const p={...api.sample,N:-160,Mx:8,My:4},r=calc(p);
  near(r.qmax,0);near(r.pct,0);
  for(const a of r.rods)near(a.T,-p.N/p.n-p.Mx*1000*a.y/r.rods.reduce((s,b)=>s+b.y**2,0)-p.My*1000*a.x/r.rods.reduce((s,b)=>s+b.x**2,0));
  checkBalance(p,r);
});
test("porcas e graute, solução fechada para compressão centrada",()=>{
  const p={...api.sample,N:650,Mx:0,My:0,mode:1},r=calc(p);
  const Ag=p.B*p.L-p.n*p.pad**2, w=p.N*1000/(p.kc*Ag+p.n*p.kn);
  near(r.area,Ag);near(r.pct,100);near(r.qmax,p.kc*w);near(r.rods[0].C,p.kn*w/1000);
  near(r.d[0],w);checkBalance(p,r);
});
test("montagem, sem graute e com torção",()=>{
  const p={...api.sample,N:180,Mx:0,My:0,mode:2,Mz:10},r=calc(p);
  near(r.qmax,0);assert.equal(r.pct,null);r.rods.forEach(a=>near(a.C,p.N/p.n));
  checkBalance(p,r);
});
test("mudança de sinal dos dois momentos espelha as reações",()=>{
  const r=calc({mode:1}),rev=calc({Mx:-44,My:-12,mode:1});
  for(const a of r.rods){const opposite=rev.rods.find(b=>a.x===-b.x && a.y===-b.y);near(a.T,opposite.T);near(a.C,opposite.C);}
  near(r.qmax,rev.qmax);near(r.Iroot,rev.Iroot);
});
test("momento puro, corte puro e ação nula nas duas orientações e fases",()=>{
  for(const layout of [0,1])for(const mode of [0,1,2])for(const [Mx,My,Mz] of [[44,-17,3],[0,0,0]]){
    const p={...api.sample,N:0,Mx,My,Mz,layout,mode},r=calc(p);checkBalance(p,r);
    if(!Mx && !My){near(r.area,0);near(r.Iroot,0);}
  }
});
test("seção real da rosca, braço informado e pressão resistente",()=>{
  const p={...api.sample,local:1,qRd:15,core:16,arm:30,fyb:250},r=calc(p);
  const ar=Math.PI*16**2/4,wr=Math.PI*16**3/32;
  near(r.local.pressureIndex,r.qmax/15);
  near(r.local.sections[0].moment,.3);
  near(r.local.sections[0].stress,Math.hypot(r.rods[0].T*1000/ar+300000/wr,Math.sqrt(3)*4*10000/(3*ar)));
  assert.equal(calc({}).local,null);
});
test("dimensões incompatíveis e dados ausentes",()=>{
  for(const p of [{B:140},{kc:0},{N:NaN},{ki:Infinity},{mode:1,kn:0},{mode:1,pad:100},{local:1},{layout:3}]){
    assert.throws(()=>calc(p));
  }
});
test("integração independente de pressão e braços em malha de pontos para o equilíbrio",()=>{
  // Quadratura de pontos médios só para o teste. O motor calcula integrais poligonais.
  for(const mode of [0,1]){
    const p={...api.sample,mode,Mx:-38,My:15,Mz:-3},r=calc(p);
    const nx=320,ny=480,dx=p.B/nx,dy=p.L/ny;
    let force=0,mx=0,my=0;
    for(let ix=0;ix<nx;ix++)for(let iy=0;iy<ny;iy++){
      const x=-p.B/2+(ix+.5)*dx,y=-p.L/2+(iy+.5)*dy;
      if(mode && r.rods.some(a=>Math.abs(x-a.x)<p.pad/2 && Math.abs(y-a.y)<p.pad/2))continue;
      const w=r.d[0]+2*y/p.L*r.d[1]+2*x/p.B*r.d[2],f=Math.max(0,w)*p.kc*dx*dy/1000;
      force+=f;mx+=f*y/1000;my+=f*x/1000;
    }
    for(const a of r.rods){const f=a.C-a.T;force+=f;mx+=f*a.y/1000;my+=f*a.x/1000;}
    near(force,p.N,.004);near(mx,p.Mx,.003);near(my,p.My,.003);
  }
});

const pedestal={hef:250,fc:30,depth:650,left:400,right:400,back:450,front:450,headed:true};
const inch=25.4,kip=4.4482216152605,psi=.006894757293168;
test("DG1 4.7-9: grupo de duas hastes tracionadas; 47 kip / aproximadamente 51,7 kip",()=>{
  const c={hef:12*inch,depth:30*inch,fc:4000*psi,left:1000,right:1000,back:1000,front:1000,headed:true};
  const a=[{x:-3*inch,y:0,T:23.5*kip},{x:3*inch,y:0,T:23.5*kip},{x:0,y:200,T:0}];
  const g=api.breakout(a,c).worst;
  near(g.A/inch**2,1512);near(g.A0/inch**2,1296);near(g.psiEcc,1);near(g.psiEdge,1);
  near(g.load/kip,47);near(g.rd/kip,51.7,.30);near(g.index,47/51.979275,1e-6);
});
test("ACI figura R17.6.2.1.2: três bordas, profundidade equivalente 4 in e projeção 200 in²",()=>{
  const c={hef:5.5*inch,fc:30,depth:300,left:5*inch,right:30*inch,front:6*inch,back:4*inch,headed:true};
  const g=api.breakout([{x:0,y:0,T:10},{x:9*inch,y:0,T:10}],c).groups[0];
  near(g.h/inch,4);near(g.A/inch**2,200);
});
test("cone de haste isolada com duas bordas e sem armadura",()=>{
  const c={...pedestal,hef:150,left:100,front:150,right:900,back:900};
  const g=api.breakout([{x:0,y:0,T:40}],c).worst;
  near(g.A,(100+225)*(150+225));near(g.A0,450**2);near(g.psiEdge,.7+.3*100/225);
  near(g.rd,.70*24*Math.sqrt(30/psi)*(150/inch)**1.5*kip/1000*g.A/g.A0*g.psiEdge);
});
test("excentricidades ortogonais, grupos independentes e combinação sem tração",()=>{
  const c={...pedestal,left:1500,right:1500,front:1500,back:1500,hef:100};
  const rods=[{x:0,y:0,T:10},{x:90,y:0,T:20},{x:0,y:90,T:70},{x:800,y:0,T:3}];
  const r=api.breakout(rods,c);
  near(r.groups[0].ex,12);near(r.groups[0].ey,33);near(r.groups[0].psiEcc,1/(1+12/150)/(1+33/150));
  assert.ok(r.groups.some(g=>g.ids.length===1&&g.ids[0]===4));
  assert.equal(api.breakout([{x:0,y:0,T:0}],c).worst,null);
});
test("embutimento incompatível, ausência de resistência e haste além da borda",()=>{
  for(const c of [{...pedestal,hef:650},{...pedestal,fc:0},{...pedestal,fc:75},{...pedestal,left:100}])
    assert.throws(()=>api.breakout([{x:-101,y:0,T:45}],c));
});
test("placa sobre graute com furos alargados; contato líquido e nenhuma compressão pelas porcas",()=>{
  const r=calc({hole:32,N:450,Mx:0,My:0});
  near(r.Ag,320*480-6*Math.PI*16**2);near(r.area,r.Ag,1e-6);near(r.qmax,450000/r.Ag);near(r.Cg,450);
  near(r.rods.reduce((sum,a)=>sum+a.C,0),0);assert.throws(()=>calc({hole:15}));assert.throws(()=>calc({hole:81}));
});
const positions=api.calculate(api.sample).rods.map(a=>[a.x,a.y]);
const centered=positions.map(()=>[0,0]);
function balanceShear(contact,loads){
  const forces=contact.forces;
  near(forces.reduce((s,f)=>s+f[0],0),loads.Vx,1e-6);
  near(forces.reduce((s,f)=>s+f[1],0),loads.Vy,1e-6);
  near(forces.reduce((s,f,i)=>s+(positions[i][0]*f[1]-positions[i][1]*f[0])/1000,0),loads.Mz,1e-6);
}
test("furo 33 mm, barra 3/4 pol. centrada, solução fechada de translação",()=>{
  const r=api.distributeAfterSlip(positions,api.sample,33,19.05,20,centered);
  near(r.gap,6.975);near(r.rotation,0);near(Math.hypot(r.ux,r.uy),6.975+60/(6*20));
  for(const [vx,vy] of r.forces){near(vx,8);near(vy,-6);}
  balanceShear(r,api.sample);
});
test("desvios de locação podem mobilizar duas hastes em vez de seis",()=>{
  const offsets=[[5,0],[0,2],[-1,0],[0,2],[0,-2],[4,-2]];
  const r=api.calculate({...api.sample,hole:33},{k:20,offsets});
  assert.equal(r.rods.filter(a=>a.V>0.001).length,2);
  assert.ok(r.Imax>1);balanceShear(r.contact,api.sample);
  for(const [i,a] of r.rods.entries()){
    const displacement=[offsets[i][0]+r.contact.ux-a.y*r.contact.rotation,offsets[i][1]+r.contact.uy+a.x*r.contact.rotation];
    near(a.V,20*Math.max(0,Math.hypot(...displacement)-6.975),1e-6);
  }
});
test("torção pura, combinação geral, reversão, repouso e desvios incompatíveis",()=>{
  for(const [Vx,Vy,Mz] of [[0,0,17],[-12,50,-9],[0,0,0],[1e-5,0,1e-8]]){
    const load={Vx,Vy,Mz};const r=api.distributeAfterSlip(positions,load,33,19.05,20,centered);
    balanceShear(r,load);
    if(!Vx&&!Vy&&!Mz)near(Math.hypot(r.ux,r.uy,r.rotation),0);
  }
  assert.throws(()=>api.distributeAfterSlip(positions,api.sample,33,19.05,20,[[7,0],...centered.slice(1)]));
  assert.throws(()=>api.distributeAfterSlip(positions,api.sample,33,19.05,20,[]));
});
