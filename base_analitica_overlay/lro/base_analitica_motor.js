
"use strict";
// mm, N e MPa no motor. O contato equivale a uma fundação normal unilateral.
const BaseAnalitica = (() => {
  const dot = (a,b) => a.reduce((s,v,i)=>s+v*b[i],0);
  const zeros = () => Array.from({length:3},()=>[0,0,0]);
  const rect = (x0,x1,y0,y1) => [[x0,y0],[x1,y0],[x1,y1],[x0,y1]];
  function clip(poly,field) {
    const out=[];
    for(let j=0;j<poly.length;j++){
      const a=poly[j], b=poly[(j+1)%poly.length], fa=field(...a), fb=field(...b);
      if(fa>=0) out.push(a);
      if((fa<0 && fb>0)||(fb<0 && fa>0)){
        const t=fa/(fa-fb);
        out.push([a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1])]);
      }
    }
    return out;
  }
  // Exact for cubics, including pressure × transverse share × root lever.
  function integrate(poly,fn) {
    const a=poly[0];
    for(let j=1;j+1<poly.length;j++){
      const b=poly[j],c=poly[j+1];
      const area=Math.abs((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))/2;
      if(!area)continue;
      fn((a[0]+b[0]+c[0])/3,(a[1]+b[1]+c[1])/3,-27*area/48);
      for(const p of [a,b,c]){
        fn((a[0]+b[0]+c[0]+2*p[0])/5,(a[1]+b[1]+c[1]+2*p[1])/5,25*area/48);
      }
    }
  }
  function solve3(H,f) {
    const m=H.map((r,i)=>[...r,f[i]]), scale=Math.max(...H.flat().map(Math.abs));
    for(let j=0;j<3;j++){
      let k=j;
      for(let i=j+1;i<3;i++) if(Math.abs(m[i][j])>Math.abs(m[k][j])) k=i;
      if(Math.abs(m[k][j])<=scale*1e-13) throw Error("Rigidez singular. Confira a disposição e as rigidezes dos apoios.");
      [m[j],m[k]]=[m[k],m[j]];
      for(let i=j+1;i<3;i++){
        const t=m[i][j]/m[j][j];
        for(let n=j;n<4;n++)m[i][n]-=t*m[j][n];
      }
    }
    const d=[0,0,0];
    for(let i=2;i>=0;i--)d[i]=(m[i][3]-dot(m[i].slice(0,3),d))/m[i][i];
    return d;
  }
  function addSpring(H,b,k){
    for(let i=0;i<3;i++)for(let j=0;j<3;j++)H[i][j]+=k*b[i]*b[j];
  }
  function validate(p){
    for(const [key,n] of Object.entries(p))if(!Number.isFinite(n))throw Error("Informe um valor numérico válido em "+key+".");
    for(const k of ["B","L","d","bf","ts","h","ax","ay","kc","ki","db","fub","fy","ga1","ga2"])
      if(!(p[k]>0))throw Error("Dimensões, rigidezes e resistências devem ser positivas.");
    if(![4,6,8].includes(p.n)||![0,1,2].includes(p.mode)||![0,1].includes(p.layout)||![0,1].includes(p.local))throw Error("Escolha uma configuração prevista.");
    if(p.bf+2*p.ts>=p.B||p.d>=p.L||2*p.ax>=p.B||2*p.ay>=p.L)throw Error("Confira se o W, as chapas e as hastes cabem na placa.");
    const dx=2*p.ax/(p.layout===0?1:p.n/2-1),dy=2*p.ay/(p.layout===0?p.n/2-1:1);
    if(p.local && (!(p.qRd>0)||!(p.core>0 && p.core<p.db)||!(p.arm>0)||!(p.fyb>0 && p.fyb<=p.fub)))
      throw Error("Informe qRd e braço positivos, diâmetro de raiz inferior ao nominal e fy da haste compatível com fu.");
    if(p.hole && (!(p.hole>p.db)||p.hole*1.001>=Math.min(dx,dy,p.B-2*p.ax,p.L-2*p.ay)))
      throw Error("Confira o diâmetro do furo alargado, suas distâncias às bordas e o espaçamento.");
    if(dx<=p.db||dy<=p.db||2*p.ax+p.db>=p.B||2*p.ay+p.db>=p.L)throw Error("Hastes sobrepostas ou sem espaço para a seção bruta junto à borda.");
    if(p.mode!==0 && (!(p.kn>0)||!(p.pad>=p.db)||p.pad>=dx||p.pad>=dy||2*p.ax+p.pad>=p.B||2*p.ay+p.pad>=p.L))
      throw Error("Confira a rigidez e o lado da área excluída por porca. As áreas devem caber na placa, conter a haste e ser distintas.");
  }
  const sample={N:84,Mx:44,My:12,Vx:48,Vy:-36,Mz:0,B:320,L:480,d:266,bf:148,ts:10,h:120,ax:120,ay:200,n:6,fy:250,ga1:1.10,db:19.05,fub:400,ga2:1.35,kc:20,ki:100000,mode:0,kn:100000,pad:36,layout:0,local:0,qRd:0,core:0,arm:0,fyb:0};
  function calculate(p, lateral=null){
    validate(p);
    const {B,L,kc,ki}=p, basis=(x,y)=>[1,2*y/L,2*x/B];
    const anchors=[];
    for(const sign of [-1,1])for(let j=0;j<p.n/2;j++){
      const f=-1+2*j/(p.n/2-1);
      anchors.push(p.layout===0?[sign*p.ax,f*p.ay]:[f*p.ax,sign*p.ay]);
    }
    const boundary=rect(-B/2,B/2,-L/2,L/2);
    let footprints=[];
    if(p.mode!==0)footprints=anchors.map(([x,y])=>rect(x-p.pad/2,x+p.pad/2,y-p.pad/2,y+p.pad/2));
    else if(p.hole){
      // Equal-area regular polygon for the round opening; no surface mesh.
      const n=64,r=(p.hole/2)*Math.sqrt(2*Math.PI/(n*Math.sin(2*Math.PI/n)));
      footprints=anchors.map(([x,y])=>Array.from({length:n},(_,i)=>{
        const theta=2*Math.PI*i/n;return [x+r*Math.cos(theta),y+r*Math.sin(theta)];
      }));
    }
    const F=[p.N*1000,p.Mx*2e6/L,p.My*2e6/B],withGrout=p.mode!==2;
    function state(d){
      const plane=(x,y)=>dot(basis(x,y),d);
      const poly=withGrout?clip(boundary,plane):[];
      const patches=withGrout?footprints.map(g=>clip(g,plane)):[];
      const H=zeros();
      for(const [idx,g] of [poly,...patches].entries())integrate(g,(x,y,da)=>addSpring(H,basis(x,y),(idx===0?1:-1)*kc*da));
      for(const [x,y] of anchors){
        const b=basis(x,y),w=dot(b,d);
        if(w<=0)addSpring(H,b,ki);
        if(p.mode!==0 && w>=0)addSpring(H,b,p.kn);
      }
      const R=H.map(row=>dot(row,d)), residual=F.map((v,i)=>v-R[i]);
      return {H,R,residual,energy:dot(d,R)/2-dot(F,d),poly,patches,plane};
    }
    let d=[0,0,0],st=state(d),nstep=0;
    const tolerance=1e-8+1e-10*Math.hypot(...F);
    while(Math.hypot(...st.residual)>tolerance && nstep++<70){
      const step=solve3(st.H,st.residual),slope=-dot(step,st.residual);
      let ok=false;
      for(let m=0;m<36;m++){
        const t=2**(-m),next=d.map((v,i)=>v+t*step[i]),trial=state(next);
        if(trial.energy<=st.energy+1e-4*t*slope+1e-14*(1+Math.abs(st.energy))){
          d=next;st=trial;ok=true;break;
        }
      }
      if(!ok)break;
    }
    if(Math.hypot(...st.residual)>tolerance || !Number.isFinite(st.energy))throw Error("O equilíbrio da combinação não convergiu. Confira os dados.");
    const all=[st.poly,...st.patches], pressure=(x,y)=>kc*Math.max(st.plane(x,y),0);
    let area=0,Cg=0;
    for(const [i,g] of all.entries())integrate(g,(x,y,da)=>{
      const a=(i===0?1:-1)*da;area+=a;Cg+=a*pressure(x,y);
    });
    const excluded=p.mode===0?footprints.length*Math.PI*(p.hole||0)**2/4:footprints.length*p.pad*p.pad;
    const Ag=withGrout?B*L-excluded:0;
    const qmax=withGrout?Math.max(0,...boundary.map(v=>pressure(...v))):0;
    // For zero vertical actions the entire plane is tangent with zero pressure.
    if(qmax===0)area=0;
    const J=anchors.reduce((a,[x,y])=>a+x*x+y*y,0),Ab=Math.PI*p.db**2/4;
    const TRd=0.75*Ab*p.fub/p.ga2/1000,VRd=0.45*Ab*p.fub/p.ga2/1000;
    const contact=lateral?distributeAfterSlip(anchors,p,p.hole,p.db,lateral.k,lateral.offsets):null;
    const rods=anchors.map(([x,y],i)=>{
      const w=st.plane(x,y),T=ki*Math.max(0,-w)/1000,C=p.mode===0?0:p.kn*Math.max(0,w)/1000;
      const [vx,vy]=contact?contact.forces[i]:[p.Vx/p.n-p.Mz*1000*y/J,p.Vy/p.n+p.Mz*1000*x/J];
      const V=Math.hypot(vx,vy);
      return {x,y,T,C,vx,vy,V,I:(T/TRd)**2+(V/VRd)**2};
    });
    const s=(p.bf+p.ts)/2, wings=[];
    for(const side of [1,-1])for(const line of [-1,1]){
      const lever=y=>side*y-p.d/2, share=x=>(1+line*x/s)/2;
      let V=0,M=0;
      for(const [idx,g] of all.entries())integrate(clip(g,(x,y)=>lever(y)),(x,y,da)=>{
        const force=(idx===0?1:-1)*da*pressure(x,y)*share(x)/1000;
        V+=force;M+=force*lever(y)/1000;
      });
      for(const a of rods)if(lever(a.y)>0){
        const force=(a.C-a.T)*share(a.x);V+=force;M+=force*lever(a.y)/1000;
      }
      const sigma=6*Math.abs(M)*1e6/(p.ts*p.h**2);
      wings.push({side,line:line*s,V,M,sigma,I:sigma/(p.fy/p.ga1)});
    }
    // Longitudinal beam idealisation. Resolve BOTH transverse reactions on
    // each cut, using the same pressure, holes and anchor sign as at the root.
    // Loads are applied to a continuous beam with two discrete flange supports.
    const strips=[];
    if(p.flat!==undefined){
      const face=p.d/2,ext=L/2-face;
      const support=(p.d-p.tf)/2;
      const cuts=new Set([-face-p.flat,face+p.flat,-support,support]);
      for(let i=0;i<=48;i++){
        cuts.add(-face+p.d*i/48);
        cuts.add(face+ext*i/48);
        cuts.add(-face-ext*i/48);
      }
      for(const a of rods)for(const off of [-p.hole/2,0,p.hole/2])cuts.add(a.y+off);
      function loadRight(y){
        const values=[[0,0],[0,0]];
        for(const [idx,g] of all.entries())integrate(clip(g,(x,v)=>v-y),(x,v,da)=>{
          const f=(idx===0?1:-1)*da*pressure(x,v);
          for(let j=0;j<2;j++){
            const force=f*(1+(2*j-1)*x/s)/2;
            values[j][0]+=force;values[j][1]+=force*(v-y);
          }
        });
        for(const a of rods)if(a.y>y)for(let j=0;j<2;j++){
          const force=1000*(a.C-a.T)*(1+(2*j-1)*a.x/s)/2;
          values[j][0]+=force;values[j][1]+=force*(a.y-y);
        }
        return values;
      }
      const total=loadRight(-L/2);
      for(let j=0;j<2;j++){
        const [P,Q]=total[j],Rplus=(Q-(L/2-support)*P)/(2*support);
        strips.push({line:(2*j-1)*s, Rminus:P-Rplus, Rplus, cuts:[]});
      }
      for(const y of [...cuts].sort((a,b)=>a-b)){
        const height=p.h-Math.max(0,Math.abs(y)-face-p.flat)*(p.h-p.flat)/(ext-p.flat);
        if(height<=1e-8)continue;
        const slice=loadRight(y);
        for(let j=0;j<2;j++){
          const line=strips[j], [F,U]=slice[j];
          let V=F,M=U,jump=0;
          for(const a of rods)if(a.y===y)jump+=1000*(a.C-a.T)*(1+(2*j-1)*a.x/s)/2;
          for(const [yr,R] of [[support,line.Rplus],[-support,line.Rminus]]){
            if(yr>y){V-=R;M-=R*(yr-y);}
            if(yr===y)jump-=R;
          }
          line.cuts.push({y,height,V:Math.max(Math.abs(V),Math.abs(V+jump)),M});
        }
      }
    }
    let local=null;
    if(p.local){
      const Ar=Math.PI*p.core**2/4,Wr=Math.PI*p.core**3/32;
      const sections=rods.map(a=>{
        const moment=a.V*p.arm/1000;
        const normal=Math.max(a.C,a.T)*1000/Ar+moment*1e6/Wr;
        const shear=4*a.V*1000/(3*Ar),stress=Math.hypot(normal,Math.sqrt(3)*shear);
        return {moment,stress,index:stress/(p.fyb/p.ga1)};
      });
      local={pressureIndex:withGrout?qmax/p.qRd:null,sections};
    }
    const Imax=Math.max(...rods.map(a=>a.I)),Iroot=Math.max(...wings.map(w=>w.I));
    return {rods,wings,strips,local,contact,Imax,Iroot,Cg:Cg/1000,Ag,area,pct:Ag?100*area/Ag:null,qmax,poly:qmax>0?st.poly:[],footprints,TRd,VRd,
      residual:[st.residual[0]/1000,st.residual[1]*L/2e6,st.residual[2]*B/2e6],d};
  }
    // Área da união de projeções retangulares, já cortadas pelas faces do pedestal.
  function unionArea(boxes){
    const xs=[...new Set(boxes.flatMap(b=>[b[0],b[1]]))].sort((a,b)=>a-b);
    let area=0;
    for(let i=1;i<xs.length;i++){
      const band=boxes.filter(b=>b[0]<xs[i] && b[1]>xs[i-1]).sort((a,b)=>a[2]-b[2]);
      let end=-Infinity,length=0;
      for(const b of band){
        length+=Math.max(0,b[3]-Math.max(end,b[2]));
        end=Math.max(end,b[3]);
      }
      area+=(xs[i]-xs[i-1])*length;
    }
    return area;
  }
  function breakout(rods,c){
    const {hef,fc,depth,left,right,back,front}=c;
    for(const v of [hef,fc,depth,left,right,back,front])if(!Number.isFinite(v)||v<=0)
      throw Error("Informe embutimento, resistência, altura e quatro distâncias às faces positivas.");
    if(hef>=depth)throw Error("A face de apoio da ancoragem deve ficar dentro do bloco.");
    if(fc>10000*0.006894757293168)throw Error("A resistência informada supera o limite de 10.000 psi deste modelo para chumbadores concretados.");
    for(const a of rods)if(a.x<=-left || a.x>=right || a.y<=-back || a.y>=front)
      throw Error("Há uma haste fora do contorno de concreto informado.");
    if(rods.some(a=>![a.x,a.y,a.T].every(Number.isFinite)||a.T<0))throw Error("Tração ou coordenada inválida no grupo de hastes.");
    const active=rods.map((a,i)=>({...a,id:i+1})).filter(a=>a.T>0);
    if(!active.length)return {groups:[],worst:null};
    const remaining=new Set(active),groups=[];
    while(remaining.size){
      const first=remaining.values().next().value, group=[first];remaining.delete(first);
      for(let i=0;i<group.length;i++)for(const b of remaining){
        if(Math.hypot(group[i].x-b.x,group[i].y-b.y)<3*hef){group.push(b);remaining.delete(b);}
      }
      groups.push(group);
    }
    function capacity(group){
      const xs=group.map(a=>a.x),ys=group.map(a=>a.y),n=group.length;
      const edge=[left+Math.min(...xs),right-Math.max(...xs),back+Math.min(...ys),front-Math.max(...ys)];
      const near=edge.filter(d=>d<1.5*hef);
      // Maximum adjacent spacing in the actual orthogonal anchor rows.
      let spacing=0;
      for(const [axis,along] of [["x","y"],["y","x"]]){
        for(const line of new Set(group.map(a=>a[axis]))){
          const vals=group.filter(a=>a[axis]===line).map(a=>a[along]).sort((a,b)=>a-b);
          for(let j=1;j<vals.length;j++)spacing=Math.max(spacing,vals[j]-vals[j-1]);
        }
      }
      const h=near.length>=3?Math.min(hef,Math.max(Math.max(...near)/1.5,spacing/3)):hef;
      const reach=1.5*h,A0=9*h*h,boxes=group.map(({x,y})=>[
        Math.max(-left,x-reach),Math.min(right,x+reach),Math.max(-back,y-reach),Math.min(front,y+reach)]);
      const A=Math.min(n*A0,unionArea(boxes)),load=group.reduce((s,a)=>s+a.T,0);
      const ecc=axis=>Math.abs(group.reduce((s,a)=>s+a[axis]*(a.T/load-1/n),0));
      const ex=ecc("x"),ey=ecc("y"),psiEcc=1/((1+ex/reach)*(1+ey/reach));
      const psiEdge=Math.min(1,0.7+0.3*Math.min(...edge)/reach);
      // DG1 uses US customary coefficients. Convert only at the module boundary.
      const hIn=h/25.4,psi=fc/0.006894757293168;
      let nbLbf=24*Math.sqrt(psi)*hIn**1.5;
      if(c.headed && hIn>=11 && hIn<=25)nbLbf=Math.max(nbLbf,16*Math.sqrt(psi)*hIn**(5/3));
      const rd=0.70*nbLbf*0.0044482216152605*A/A0*psiEcc*psiEdge;
      return {ids:group.map(a=>a.id).sort((a,b)=>a-b),h,A,A0,ex,ey,psiEcc,psiEdge,rd,load,index:load/rd};
    }
    const checks=groups.map(capacity);
    // Also check individual anchor demands at a nearby free edge.
    for(const g of groups)if(g.length>1)for(const a of g)checks.push(capacity([a]));
    return {groups:checks,worst:checks.reduce((a,b)=>a.index>=b.index?a:b)};
  }
  // Compatibilidade no plano da placa rígida. k em kN/mm, F em kN.
  function distributeAfterSlip(anchors,load,dh,db,k,offsets){
    const gap=(dh-db)/2;
    if(!(gap>0 && k>0 && Number.isFinite(k)))throw Error("Confira a folga do furo e a rigidez lateral positiva por haste.");
    if(offsets.length!==anchors.length || offsets.some(v=>v.length!==2||v.some(t=>!Number.isFinite(t))||Math.hypot(...v)>gap+1e-10))
      throw Error("Informe um par de desvios por haste, com módulo menor ou igual à folga radial.");
    const radius=Math.max(...anchors.map(a=>Math.hypot(...a)));
    const maps=anchors.map(([x,y])=>[[1,0,-y/radius],[0,1,x/radius]]);
    const F=[load.Vx,load.Vy,load.Mz*1000/radius];
    const K0=zeros();
    for(const [bx,by] of maps){addSpring(K0,bx,k);addSpring(K0,by,k);}
    function evaluate(d){
      const H=zeros(),R=[0,0,0],forces=[];let energy=-dot(d,F);
      for(const [i,[bx,by]] of maps.entries()){
        const x=offsets[i][0]+dot(bx,d),y=offsets[i][1]+dot(by,d),r=Math.hypot(x,y);
        const extension=Math.max(0,r-gap);
        if(extension===0){forces.push([0,0]);continue;}
        const ex=x/r,ey=y/r,f=k*extension;
        const normal=bx.map((b,j)=>b*ex+by[j]*ey), tangential=k*extension/r;
        forces.push([f*ex,f*ey]);energy+=0.5*k*extension**2;
        for(let j=0;j<3;j++)R[j]+=f*normal[j];
        addSpring(H,bx,tangential);addSpring(H,by,tangential);addSpring(H,normal,k-tangential);
      }
      return {forces,H,energy,residual:F.map((v,i)=>v-R[i])};
    }
    const norm=Math.hypot(...F),step0=solve3(K0,F);
    let d=[0,0,0];
    if(norm>0){
      // Advance to the first contact along the elastic predictor, including pure torsion.
      let first=Infinity;
      for(const [i,[bx,by]] of maps.entries()){
        const dx=dot(bx,step0),dy=dot(by,step0),v2=dx*dx+dy*dy;
        if(!v2)continue;
        const [ox,oy]=offsets[i],b=ox*dx+oy*dy;
        first=Math.min(first,(-b+Math.sqrt(Math.max(0,b*b+v2*(gap**2-ox**2-oy**2))))/v2);
      }
      d=step0.map(v=>v*(1+first));
    }
    let state=evaluate(d);
    const tolerance=1e-9*(1+norm);
    for(let iter=0;Math.hypot(...state.residual)>tolerance && iter<100;iter++){
      for(let j=0;j<3;j++)state.H[j][j]+=1e-7*k*anchors.length;
      const direction=solve3(state.H,state.residual),slope=dot(direction,state.residual);
      let changed=false;
      for(let j=0;j<48;j++){
        const t=2**(-j),next=d.map((v,i)=>v+t*direction[i]),trial=evaluate(next);
        if(trial.energy<=state.energy-1e-4*t*slope+1e-13*(1+Math.abs(state.energy))){
          d=next;state=trial;changed=true;break;
        }
      }
      if(!changed)break;
    }
    if(Math.hypot(...state.residual)>tolerance)throw Error("O cálculo de contato após o deslizamento não fechou o equilíbrio. Confira os desvios e a rigidez informados.");
    return {gap,ux:d[0],uy:d[1],rotation:d[2]/radius,forces:state.forces};
  }
  return {calculate,sample,breakout,distributeAfterSlip};
})();
