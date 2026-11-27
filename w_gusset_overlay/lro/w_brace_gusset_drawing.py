"""Dimensioned current geometry, using the same coordinates as the calculation.

All figures are orthographic/proportional. Compression guides distinguish
measured lengths from the effective length under the selected method.
"""
from io import BytesIO
import math
from .w_brace_gusset import geometry,point,stability_geometry,stability_data

INK='#213e51';BLUE='#327fa2';LIGHT='#d8e9f1';GREEN='#478b77';PALE='#e2f0e9';ORANGE='#c47a24';GREY='#718799'

def num(v,digits=1):return f'{v:.{digits}f}'.rstrip('0').rstrip('.').replace('.',',')

def dim(ax,p1,p2,label,offset=0.,gid=None,color=INK,text_offset=5.,size=8):
    """Dimension between true endpoints, offset perpendicular to its direction."""
    import numpy as np
    p1=np.asarray(p1,dtype=float);p2=np.asarray(p2,dtype=float);v=p2-p1;length=float(np.linalg.norm(v))
    if length<1e-8:return
    normal=np.array([-v[1],v[0]])/length;a=p1+normal*offset;b=p2+normal*offset
    extension=math.copysign(max(2.,abs(offset)*.08),offset) if offset else 0.
    if offset:
        for p,q in ((p1,a),(p2,b)):ax.plot([p[0],q[0]+normal[0]*extension],[p[1],q[1]+normal[1]*extension],color=color,lw=.55)
    line=ax.annotate('',xy=a,xytext=b,arrowprops=dict(arrowstyle='<->',color=color,lw=.75,shrinkA=0,shrinkB=0,mutation_scale=8))
    if gid:line.arrow_patch.set_gid(gid)
    angle=math.degrees(math.atan2(v[1],v[0]));angle=(angle+90)%180-90
    mid=(a+b)/2
    txt=ax.annotate(label,mid,xytext=(normal[0]*text_offset,normal[1]*text_offset),textcoords='offset points',
        ha='center',va='center',fontsize=size,rotation=angle,rotation_mode='anchor',color=color,
        bbox=dict(fc='white',ec='none',pad=.5,alpha=.94))
    if gid:txt.set_gid(gid+'_label')

def note(ax,text,xy,offset,ha='left',color=INK,size=8):
    return ax.annotate(text,xy=xy,xytext=offset,textcoords='offset points',fontsize=size,color=color,ha=ha,
        va='center',arrowprops=dict(arrowstyle='-',lw=.65,color=color),bbox=dict(fc='white',ec='none',pad=1,alpha=.9))

def _style(ax,title):
    ax.set_aspect('equal');ax.axis('off');ax.set_title(title,loc='left',fontsize=10.5,fontweight='bold',color=INK,pad=12)

def _bolts(ax,c,g,local=False):
    from matplotlib.patches import Circle
    for i,p in enumerate(g['bolts'] if local else g['bolt_xy'],1):
        ax.add_patch(Circle(p,g['dh']/2,facecolor='white',edgecolor=INK,lw=.85,gid=f'hole_{"detail" if local else "elevation"}_{i}'))
        r=c.db*.23
        ax.plot([p[0]-r,p[0]+r],[p[1],p[1]],color=GREY,lw=.5)
        ax.plot([p[0],p[0]],[p[1]-r,p[1]+r],color=GREY,lw=.5)

def _elevation(ax,c,g,dimensions=True):
    from matplotlib.patches import Polygon,Rectangle,Arc
    b=g['brace'];col=g['column'];d=b['d'];end=g['cope'];tail=end+max(100.,.45*d)
    yy=[v[1] for v in g['polygon']]+[point(g,tail,d/2)[1],point(g,0,-d/2)[1]]
    y0=min(yy)-.20*d;y1=max(yy)+.18*d
    # Real profile depth and flange thickness; only column length is cropped.
    ax.add_patch(Rectangle((-col['d'],y0),col['d'],y1-y0,fc=LIGHT,ec=BLUE,lw=1.,gid='column_current'))
    for x in (-col['d'], -col['tf']):
        ax.add_patch(Rectangle((x,y0),col['tf'],y1-y0,fc='#9dc3d4',ec=BLUE,lw=.6))
    ax.text(-col['d']/2,(y0+y1)/2,'COLUNA W\ntrecho representado',ha='center',va='center',rotation=90,fontsize=8,color=INK)
    ax.add_patch(Polygon(g['polygon'],fc=PALE,ec=GREEN,lw=1.3,gid='gusset_current'))
    ax.plot([0,0],[g['root_y0'],g['root_y1']],color=ORANGE,lw=3,gid='root_weld')
    web=[point(g,0,-d/2),point(g,tail,-d/2),point(g,tail,d/2),point(g,0,d/2)]
    ax.add_patch(Polygon(web,fc=LIGHT,alpha=.68,ec=BLUE,lw=1.1,gid='brace_current'))
    for q in (-d/2,d/2):
        ax.plot(*zip(point(g,end,q),point(g,tail,q)),color=BLUE,lw=3.3)
    ax.plot(*zip(point(g,end,-d/2),point(g,end,d/2)),color=BLUE,lw=.9,ls='--')
    ax.plot(*zip(point(g,-12,0),point(g,tail+30,0)),color=GREY,lw=.7,ls='-.')
    _bolts(ax,c,g)
    if dimensions:
        dim(ax,(-col['d'],y1),(0,y1),'d coluna = '+num(col['d']),offset=.13*d,gid='dimension_column_d')
        dim(ax,(0,g['root_y0']),(0,g['root_y1']),'H solda = '+num(g['root_length']),offset=col['tf']+.12*d,gid='dimension_root')
        dim(ax,point(g,tail,-d/2),point(g,tail,d/2),'d = '+num(d),offset=-.16*d,gid='dimension_brace_d')
        p=point(g,0,d/2)
        # Horizontal clearance at the nearest physical brace corner.
        dim(ax,(0,p[1]),p,'10',offset=.2*d,gid='dimension_column_gap',text_offset=7)
        s=g['tip']*.70
        dim(ax,point(g,s,-d/2-20),point(g,s,-d/2),'20',offset=0.,gid='dimension_lower_offset',text_offset=-12)
        tip=point(g,g['tip'],d/2);ret=point(g,end,d/2)
        dim(ax,tip,ret,'10',offset=.15*d,gid='dimension_return_gap',text_offset=7)
        # True 35° angle between top edge and the brace axis, placed at top tip.
        top=g['polygon'][2];radius=.22*d
        a1=c.theta+145;a2=c.theta+180
        ax.add_patch(Arc(top,2*radius,2*radius,theta1=a1,theta2=a2,color=GREEN,lw=.8,gid='angle_top_35'))
        ray=(top[0]-radius*1.3*g['co'],top[1]-radius*1.3*g['si'])
        ax.plot([top[0],ray[0]],[top[1],ray[1]],color=GREEN,ls='--',lw=.6)
        mid=math.radians((a1+a2)/2)
        ax.text(top[0]+radius*1.4*math.cos(mid),top[1]+radius*1.4*math.sin(mid),'35°',fontsize=8,color=GREEN,ha='center',bbox=dict(fc='white',ec='none',pad=.3))
        # Angle to horizontal, outside the connected region.
        center=point(g,tail,0);ra=.20*d
        ax.plot([center[0],center[0]+ra*1.45],[center[1],center[1]],color=GREY,lw=.6,ls='--')
        ax.add_patch(Arc(center,2*ra,2*ra,theta1=0,theta2=c.theta,color=INK,lw=.7,gid='angle_theta'))
        ax.text(center[0]+ra*1.6,center[1]+ra*.25,'θ = '+num(c.theta)+'°',fontsize=8,color=INK)
    ax.autoscale_view();ax.margins(x=.16,y=.19)
    return tail

def _bolt_detail(ax,c,g):
    from matplotlib.patches import Rectangle
    d=g['brace']['d'];tail=g['cope']+max(45.,d*.20)
    ax.add_patch(Rectangle((0,-d/2),tail,d,fc=LIGHT,ec=BLUE,lw=1.,gid='bolt_detail_web'))
    ax.plot([g['tip']]*2,[-d/2,d/2],color=GREEN,ls='--',lw=1.)
    ax.plot([g['cope']]*2,[-d/2,d/2],color=BLUE,ls='--',lw=1.)
    for q in (-d/2,d/2):ax.plot([g['cope'],tail],[q,q],color=BLUE,lw=3)
    _bolts(ax,c,g,local=True)
    y=-d/2
    dim(ax,(0,y),(g['first'],y),'e₁ = '+num(c.brace_end),offset=-30,gid='dimension_end_brace')
    if c.rows>1:
        dim(ax,(g['first'],y),(g['last'],y),str(c.rows-1)+' × '+num(c.pitch)+' = '+num(g['last']-g['first']),offset=-30,gid='dimension_pitch')
    dim(ax,(g['last'],y),(g['tip'],y),'e₂ = '+num(c.gusset_end),offset=-30,gid='dimension_end_gusset')
    dim(ax,(0,y),(g['cope'],y),'Recorte = '+num(g['cope']),offset=-70,gid='dimension_cope')
    if c.columns>1:
        q=(c.columns-1)*c.gauge/2
        dim(ax,(g['first'],-q),(g['first'],q),str(c.columns-1)+' × '+num(c.gauge)+' = '+num(2*q),offset=g['first']+28,gid='dimension_gauge')
    dim(ax,(g['tip'],d/2),(g['cope'],d/2),'10',offset=25,gid='dimension_detail_gap',text_offset=7)
    ax.text(tail/2,d/2+58,f'{c.rows} posições × {c.columns} linhas · {g["n"]} parafusos Ø{num(c.db,2)}\nFuros Ø{num(g["dh"],2)}; vista da alma rebatida',ha='center',va='bottom',fontsize=8,color=INK)
    ax.set(xlim=(-max(65.,g['first']*.3),tail+25),ylim=(-d/2-100,d/2+100))

def _section(ax,g,cut):
    from matplotlib.patches import Rectangle
    b=g['brace'];d=b['d'];tw=b['tw'];bf=b['bf'];tf=b['tf'];width=tw if cut else bf
    ax.add_patch(Rectangle((-tw/2,0),tw,d,fc=LIGHT,ec=BLUE,lw=.8,gid='section_web_'+('cut' if cut else 'full')))
    for y in (0,d-tf):ax.add_patch(Rectangle((-width/2,y),width,tf,fc=BLUE,ec=BLUE,lw=.8))
    if cut:
        for y in (0,d-tf):
            for x in (-bf/2,tw/2):ax.add_patch(Rectangle((x,y),(bf-tw)/2,tf,fc='none',ec='#c5a389',hatch='////',lw=.5))
    tag='cut' if cut else 'full'
    dim(ax,(-bf/2,0),(-bf/2,d),'d = '+num(d),offset=25,gid='dimension_section_d_'+tag,text_offset=7)
    dim(ax,(-width/2,d),(width/2,d),('tw = ' if cut else 'bf = ')+num(width),offset=23,gid='dimension_section_width_'+tag,text_offset=7)
    ax.text(0,-24,'tw = '+num(tw)+'; tf = '+num(tf) if not cut else 'Faixa central preservada\nLargura = tw',ha='center',va='top',fontsize=7.5,color=INK)
    ax.set(xlim=(-bf/2-60,bf/2+30),ylim=(-55,d+60))

def _plan(ax,c,g):
    from matplotlib.patches import Rectangle
    b=g['brace'];tw=b['tw'];bf=b['bf'];tail=g['cope']+max(80.,bf*.45)
    start=-max(25.,g['cope']*.1)
    ax.add_patch(Rectangle((0,-tw/2),tail,tw,fc=LIGHT,ec=BLUE,lw=.9,gid='plan_web'))
    ax.add_patch(Rectangle((g['cope'],-bf/2),tail-g['cope'],bf,fc=LIGHT,ec=BLUE,lw=1.,gid='plan_full_flange'))
    ax.add_patch(Rectangle((0,-tw/2),tail,tw,fc=LIGHT,ec=BLUE,lw=.9))
    for y in (-bf/2,tw/2):ax.add_patch(Rectangle((0,y),g['cope'],(bf-tw)/2,fc='none',ec='#d7ad8b',hatch='///',lw=.6))
    ax.add_patch(Rectangle((start,tw/2),g['tip']-start,c.plate_t,fc=PALE,ec=GREEN,lw=1.2,gid='plan_gusset_one_face'))
    for i in range(c.rows):
        s=g['first']+i*c.pitch
        ax.plot([s,s],[-tw/2-c.db*.25,tw/2+c.plate_t+c.db*.25],color=INK,lw=1.,gid='plan_bolt_'+str(i+1))
    dim(ax,(g['tip'],bf/2),(g['cope'],bf/2),'10',offset=20,gid='dimension_plan_gap',text_offset=7)
    note(ax,'Gusset: t = '+num(c.plate_t)+'\nem uma face da alma',(start*.5,tw/2+c.plate_t),(0,38))
    ax.text(g['cope']*.42,-bf/2-16,'Hachuras: projeções das mesas removidas\nParafusos em projeção; altura d preservada',ha='center',va='top',fontsize=8,color=INK)
    ax.set(xlim=(start-25,tail+25),ylim=(-bf/2-65,bf/2+80))

def figure(c):
    import matplotlib.pyplot as plt
    g=geometry(c)
    if g['root_length']<=0:raise ValueError('Ajuste o contorno do gusset para exibir o desenho.')
    with plt.rc_context({'font.family':'DejaVu Sans','svg.fonttype':'none','font.size':8}):
        fig=plt.figure(figsize=(12.5,8.8),layout='constrained')
        grid=fig.add_gridspec(2,2,width_ratios=(1.55,1),height_ratios=(1.8,1),hspace=.12,wspace=.06)
        ax=fig.add_subplot(grid[0,0]);_elevation(ax,c,g);_style(ax,'01  Vista lateral da ligação')
        ax.text(.5,-.02,'Raiz do gusset: dois filetes na mesa da coluna · perna w = '+num(c.weld_leg)+' mm',
                transform=ax.transAxes,ha='center',fontsize=8,color=ORANGE)
        ax=fig.add_subplot(grid[0,1]);_bolt_detail(ax,c,g);_style(ax,'02  Furação e comprimento do recorte')
        ax=fig.add_subplot(grid[1,0]);_plan(ax,c,g);_style(ax,'03  Vista de mesa da diagonal — trecho rebatido')
        sections=grid[1,1].subgridspec(1,2,wspace=.12)
        for k,cut in enumerate((False,True)):
            ax=fig.add_subplot(sections[0,k]);_section(ax,g,cut);_style(ax,'W recortado' if cut else 'W completo')
        fig.suptitle(c.brace+' → gusset → '+c.column,fontsize=13,fontweight='bold',color=INK)
        fig.supxlabel('Geometria atual · cotas em mm · vistas proporcionais · conferir fabricação e avisos de cálculo',fontsize=8.5,color=INK)
        return fig

def stability_figure(c):
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle,Polygon
    g=geometry(c);v=stability_geometry(g);b=g['brace'];d=b['d'];w=g['width_gusset']
    with plt.rc_context({'font.family':'DejaVu Sans','svg.fonttype':'none','font.size':8}):
        fig,axes=plt.subplots(1,2,figsize=(11.4,4.9),layout='constrained')
        a,z=axes;tail=g['cope']+max(50.,d*.2)
        a.add_patch(Rectangle((0,-d/2),tail,d,fc=LIGHT,ec=BLUE,lw=1.))
        for q in (-d/2,d/2):a.plot([g['cope'],tail],[q,q],color=BLUE,lw=3)
        a.plot([g['cope']]*2,[-d/2,d/2],color=BLUE,ls='--',lw=.8)
        a.plot([g['tip']]*2,[-d/2,d/2],color=GREEN,ls='--',lw=.8)
        _bolts(a,c,g,local=True)
        dim(a,(0,-d/2),(g['cope'],-d/2),'L recorte (D total) = '+num(v['D_total']),offset=-35,gid='stability_D_total')
        dim(a,(g['last'],d/2),(g['cope'],d/2),'D livre = '+num(v['D_after_last']),offset=45,gid='stability_D_after_last')
        note(a,'Ponta da diagonal',(0,0),(-5,0),ha='right')
        a.text(g['last'],d/2+10,'Último\nparafuso',ha='right',va='bottom',fontsize=8,color=INK)
        a.text(g['cope'],d/2+10,'Retorno das\nmesas completas',ha='left',va='bottom',fontsize=8,color=INK)
        a.set(xlim=(-90,tail+45),ylim=(-d/2-65,d/2+95));_style(a,'Diagonal: referências do trecho recortado')
        z.add_patch(Polygon(g['polygon'],fc=PALE,ec=GREEN,lw=1.1))
        z.plot([0,0],[g['root_y0'],g['root_y1']],color=ORANGE,lw=3)
        _bolts(z,c,g)
        if w>0:
            qs=(-w/2,0.,w/2)
            for q,key in zip(qs,('G_lower','G_axis','G_upper')):
                p=point(g,g['first'],q);l=v[key];root=(0.,p[1]-l*g['si'])
                z.plot([root[0],p[0]],[root[1],p[1]],ls='--' if q else '-',color=INK,lw=1.3 if q==0 else .7,gid='stability_'+key)
                if q==0:dim(z,root,p,'L gusset (G eixo) = '+num(l),offset=0.,gid='stability_G_axis_dimension',text_offset=9)
            z.plot(*zip(point(g,g['first'],-w/2),point(g,g['first'],w/2)),color=GREEN,lw=2,gid='stability_strip_width')
            z.text(.98,.04,'L nas bordas da faixa: '+num(v['G_lower'])+' e '+num(v['G_upper'])+' mm\nFaixa nominal b = '+num(w)+' mm',transform=z.transAxes,ha='right',fontsize=8,color=INK,bbox=dict(fc='white',ec='none',pad=2))
        z.autoscale_view();z.margins(.18);_style(z,'Gusset: da coluna à primeira posição de furos')
        lengths=stability_data(c,g);item=lengths['gusset'];rec=lengths['brace']
        caption=('Gusset automático · uma borda apoiada · K = 1,20 · L = '+num(item['L'])+' mm · Le = 1,20 × L = '+num(item['Le'])+' mm'
                 if item['mode']=='auto' else 'Gusset manual · Le = '+num(item['Le'])+' mm · vínculos e método conforme referência informada')
        rec_caption=('Recorte automático · hipótese de balanço · K = 2,0 · L = '+num(rec['L'])+' mm · Le = 2 × L = '+num(rec['Le'])+' mm'
                     if rec['mode']=='auto' else 'Recorte manual · Le = '+num(rec['Le'])+' mm · vínculos e método conforme referência informada')
        fig.supxlabel(rec_caption+'\n'+caption,fontsize=8.5,color=INK)
        return fig

def image_bytes(c,fmt='png',stability=False):
    import matplotlib.pyplot as plt
    f=stability_figure(c) if stability else figure(c);out=BytesIO()
    with plt.rc_context({'svg.fonttype':'none'}):f.savefig(out,format=fmt,dpi=150)
    plt.close(f);return out.getvalue()
