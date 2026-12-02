"""Scaled orthographic views of the user-defined six-rib arrangement."""
from io import BytesIO
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon,Rectangle,Circle
from .base_stiffeners import ribs,families,projection,outline,FAMILY_FIELDS,LAYOUTS,LATERAL_JOINT,closest_washer_to_weld
from .drawing_annotations import dimension

INK='#20354a'
COLORS={'web':'#5b9bc2','flange':'#d99b59'}

def max_height(c):
    return max((r.height for r in ribs(c)),default=0.)

def draw_plan(ax,c,rotated=False,labels=False):
    for r in ribs(c):
        if min(r.length,r.thickness)<=0:continue
        x0,x1,y0,y1=r.plan_box
        patch=Rectangle((y0,x0) if rotated else (x0,y0),y1-y0 if rotated else x1-x0,
                        x1-x0 if rotated else y1-y0,facecolor=COLORS[r.family],edgecolor=INK,lw=.8)
        patch.set_gid('rib_plan_'+r.id);ax.add_patch(patch)
        if labels and c.rib_fillet_leg is not None and c.rib_fillet_leg > 0:
            for side in (-1,1):
                nx,ny=-r.uy*side,r.ux*side
                a=(r.x+nx*r.thickness/2,r.y+ny*r.thickness/2)
                b=(a[0]+r.ux*r.length,a[1]+r.uy*r.length)
                leg=c.rib_fillet_leg
                points=[a,b,(b[0]+nx*leg,b[1]+ny*leg),(a[0]+nx*leg,a[1]+ny*leg)]
                if rotated:
                    points=[(y,x) for x,y in points]
                ax.add_patch(Polygon(points,closed=True,facecolor='#e3bd70',edgecolor='#81652f',
                             linewidth=.6,gid=f'rib_toe_{r.id}_{side}'))
        if r.family == 'flange':
            half = min(r.thickness,c.column.tf)/2
            x,y = [r.x-half,r.x+half], [r.y,r.y]
            if rotated:
                x,y = y,x
            joint, = ax.plot(x,y,color='#673e1b',linewidth=2.2)
            joint.set_gid('rib_cjp_'+r.id)
        if labels:
            x,y=r.tip
            if r.family == 'web' and not rotated:
                y += r.thickness/2 + max(0.,c.rib_fillet_leg or 0.)
                ax.annotate(r.id,(x,y),xytext=(-5*r.ux,3),textcoords='offset points',
                            fontsize=9,color=INK,ha='left' if r.ux<0 else 'right',va='bottom')
            else:
                if rotated:x,y=y,x
                ax.annotate(r.id,(x,y),xytext=(10*r.ux,10*r.uy),textcoords='offset points',
                            fontsize=9,color=INK,ha='right' if r.ux<0 else 'left' if r.ux>0 else 'center',
                            va='top' if r.uy<0 else 'bottom' if r.uy>0 else 'center')

def draw_section(ax,c):
    seen=set()
    for r in ribs(c):
        if not r.valid_outline:continue
        if r.family=='web':
            points=[(r.x+r.ux*u,c.tp+z) for u,z in r.profile]
        else:
            if r.x in seen:continue
            seen.add(r.x)
            points=[(r.x-r.thickness/2,c.tp),(r.x+r.thickness/2,c.tp),
                    (r.x+r.thickness/2,c.tp+r.height),(r.x-r.thickness/2,c.tp+r.height)]
        patch=Polygon(points,facecolor=COLORS[r.family],edgecolor=INK,lw=.8,alpha=.8)
        patch.set_gid('rib_section_'+r.id);ax.add_patch(patch)

def image_bytes(c,fmt='png'):
    with plt.rc_context({'font.family':'DejaVu Sans','svg.fonttype':'none','font.size':9}):
        fig=plt.figure(figsize=(11.2,6.2),layout='constrained')
        grid=fig.add_gridspec(2,2,width_ratios=(1.1,1.))
        plan=fig.add_subplot(grid[:,0]);p=c.column
        plan.add_patch(Rectangle((-c.L/2,-c.B/2),c.L,c.B,fc='#eef3f6',ec=INK,lw=1.))
        for x in (-p.d/2,p.d/2-p.tf):plan.add_patch(Rectangle((x,-p.bf/2),p.tf,p.bf,fc='#b5c3cb',ec=INK,lw=.8))
        plan.add_patch(Rectangle((-p.d/2+p.tf,-p.tw/2),p.d-2*p.tf,p.tw,fc='#b5c3cb',ec=INK,lw=.8))
        from .base_plate_details import fixed_base_washer_geometry
        washer=fixed_base_washer_geometry(c)
        side=washer['side']
        for i,(x,y) in enumerate(c.anchor_coordinates,1):
            plan.add_patch(Rectangle((x-side/2,y-side/2),side,side,fc='white',ec='#536372',
                                     lw=.85,ls='--',gid=f'rib_detail_washer_A{i}'))
            plan.add_patch(Circle((x,y),washer['plate_hole']/2,fc='none',ec='#536372',lw=.65,
                                  ls=':',gid=f'rib_detail_physical_hole_A{i}'))
            plan.add_patch(Circle((x,y),c.db/2,fc='white',ec=INK,lw=.9,gid=f'rib_detail_anchor_A{i}'))
        draw_plan(plan,c,labels=True)
        m=max(c.L,c.B)*.17
        plan.set(xlim=(-c.L/2-m,c.L/2+m),ylim=(-c.B/2-m,c.B/2+m),aspect='equal')
        plan.axis('off');plan.set_title('Planta dos enrijecedores',loc='left',fontweight='bold',color=INK,pad=15)
        dimension(plan,(-c.L/2,-c.B/2-m*.65),(c.L/2,-c.B/2-m*.65),f'L = {c.L:g}',fontsize=9,color=INK)
        dimension(plan,(-c.L/2-m*.65,-c.B/2),(-c.L/2-m*.65,c.B/2),f'B = {c.B:g}',fontsize=9,rotation=90,color=INK)
        for index,family in enumerate(('web','flange')):
            ax=fig.add_subplot(grid[index,1]);ax.axis('off');ax.set_aspect('equal')
            label='alma · 2 peças' if family=='web' else 'mesa · 4 peças'
            ax.set_title('Enrijecedores de '+label,loc='left',fontweight='bold',color=INK,pad=10)
            if family not in families(c):
                ax.text(.05,.5,'Não selecionados',transform=ax.transAxes,color='#647987');continue
            t,h,f=(getattr(c,k) for k in FAMILY_FIELDS[family]);b=projection(c,family)
            try:points=outline(b,h,f)
            except ValueError:
                ax.text(.05,.5,'Informe dimensões válidas para exibir o contorno.\nOs valores digitados foram preservados.',transform=ax.transAxes,color=INK)
                continue
            patch=Polygon(points,fc=COLORS[family],ec=INK,lw=1.);patch.set_gid('rib_profile_'+family);ax.add_patch(patch)
            m=max(b,h)*.22
            dimension(ax,(0,-m*.6),(b,-m*.6),f'b = {b:g} mm',fontsize=9,color=INK)
            dimension(ax,(-m*.5,0),(-m*.5,h),f'h = {h:g}',fontsize=9,rotation=90,color=INK)
            dimension(ax,(0,h+m*.5),(f,h+m*.5),f'p = {f:g}',fontsize=8,color=INK)
            dimension(ax,(b+m*.5,0),(b+m*.5,f),f'p = {f:g}',fontsize=8,rotation=90,color=INK)
            ax.text(b*.40,h*.25,f't = {t:g} mm',fontsize=10,color=INK,ha='center')
            ax.set(xlim=(-m,b+m*1.2),ylim=(-m,h+m))
        fig.suptitle(LAYOUTS.get(c.stiffener_detail,c.stiffener_detail),fontsize=15,fontweight='bold',color=INK)
        caption = 'Larguras até a borda da placa. O mesmo p define os dois patamares de cada família. Cotas em mm.'
        if families(c) and c.rib_fillet_leg is not None:
            caption += f'\nJuntas em T das nervuras · dois filetes contínuos de perna {c.rib_fillet_leg:g} mm.'
        if 'flange' in families(c):
            caption += '\n' + LATERAL_JOINT
        nearest = closest_washer_to_weld(c)
        if nearest is not None:
            gap,rib,anchor=nearest
            caption += (
                '\nArruelas tracejadas e filetes em ocre. Menor folga '
                + f'{gap:.2f}'.replace('.',',') + f' mm ({rib} / A{anchor}).')
        fig.supxlabel(caption,fontsize=9,color=INK)
        out=BytesIO();fig.savefig(out,format=fmt,dpi=130,facecolor='white');plt.close(fig);return out.getvalue()
