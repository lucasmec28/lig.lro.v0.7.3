"""Parametric geometry only; dimensions are not an approval of the detail."""
from io import BytesIO
import math
from .w_brace_gusset import geometry, point

def figure(c):
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon,Rectangle,Circle
    g=geometry(c);b=g['brace'];col=g['column'];d=b['d'];tip=g['tip'];end=g['cope'];tail=end+max(150.,.6*d)
    fig=plt.figure(figsize=(11,6.1),layout='constrained');gs=fig.add_gridspec(1,3,width_ratios=[4.5,1,1])
    ax=fig.add_subplot(gs[0,0]);a=fig.add_subplot(gs[0,1]);z=fig.add_subplot(gs[0,2])
    blue='#327fa2';light='#c2dce8';green='#4a9e87'
    ys=[p[1] for p in g['polygon']]+[point(g,tail,d/2)[1]]
    ax.add_patch(Rectangle((-55,min(ys)-45),55,max(ys)-min(ys)+90,facecolor=light,edgecolor=blue,lw=1.5))
    ax.plot([0,0],[g['root_y0'],g['root_y1']],color='#d68929',lw=4)
    ax.add_patch(Polygon(g['polygon'],facecolor='#deefe7',edgecolor=green,lw=1.6))
    ax.add_patch(Polygon([point(g,0,-d/2),point(g,tail,-d/2),point(g,tail,d/2),point(g,0,d/2)],facecolor=light,alpha=.72,edgecolor=blue,lw=1.3))
    for q in [-d/2,d/2]:ax.plot(*zip(point(g,end,q),point(g,tail,q)),color=blue,lw=5)
    ax.plot(*zip(point(g,end,-d/2),point(g,end,d/2)),color=blue,lw=1.1)
    ax.plot(*zip(point(g,-30,0),point(g,tail+20,0)),color='#718799',lw=.8,ls='--')
    for p in g['bolt_xy']:ax.add_patch(Circle(p,c.db/2,facecolor='white',edgecolor='#29495b',lw=1.1))
    def note(text,xy,offset):ax.annotate(text,xy=xy,xytext=offset,textcoords='offset points',fontsize=8,color='#244556',arrowprops=dict(arrowstyle='-',lw=.7,color='#617c8d'))
    note('35° em relação\nao eixo da diagonal',((g['polygon'][2][0]+g['polygon'][3][0])/2,(g['polygon'][2][1]+g['polygon'][3][1])/2),(-22,30))
    note('Dois filetes\nna mesa da coluna',(0,(g['root_y0']+g['root_y1'])/2),(-75,20))
    note('Coluna → ponta: 10 mm\nna horizontal',point(g,0,d/2),(-95,63))
    note('Retorno das mesas: 10 mm\napós a ponta do gusset',point(g,tip,-d/2),(30,-36))
    note('Borda paralela\nafastada 20 mm',point(g,tip/2,-d/2-20),(0,-43))
    ax.set_title('Geometria atual da ligação',loc='left',fontsize=12,fontweight='bold')
    ax.set_aspect('equal');ax.autoscale_view();ax.margins(.23);ax.axis('off')
    for panel,cut,title in [(a,False,'W completo'),(z,True,'W recortado')]:
        width=b['tw'] if cut else b['bf']
        panel.add_patch(Rectangle((-b['tw']/2,0),b['tw'],d,facecolor=light,edgecolor=blue))
        for y in (0,d-b['tf']):panel.add_patch(Rectangle((-width/2,y),width,b['tf'],facecolor=blue,edgecolor=blue))
        panel.set_xlim(-b['bf']*.8,b['bf']*.8);panel.set_ylim(-40,d+40);panel.set_aspect('equal');panel.axis('off');panel.set_title(title,fontsize=9)
        panel.text(0,-30,f'd = {d:g} mm',ha='center',fontsize=8)
        if cut:panel.text(0,d+20,f'largura = tw = {b["tw"]:g}',ha='center',fontsize=7)
    fig.suptitle(c.brace+' → gusset → '+c.column,fontsize=12,fontweight='bold')
    fig.text(.02,.015,f'{g["n"]} parafusos · {c.rows} posições ao longo × {c.columns} linhas na altura | Recorte {end:.1f} mm | Coluna em vista parcial',fontsize=8,color='#415d6e')
    return fig

def image_bytes(c):
    import matplotlib.pyplot as plt
    f=figure(c);buf=BytesIO();f.savefig(buf,format='png',dpi=160);plt.close(f);return buf.getvalue()
