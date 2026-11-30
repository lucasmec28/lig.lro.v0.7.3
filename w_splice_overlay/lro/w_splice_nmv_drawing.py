"""Current three-action geometry; every view shares the canonical input."""
from io import BytesIO
import matplotlib.pyplot as plt
from .models import KGF
from .w_splice_drawing import _figure as geometry_figure, _header, INK
from .w_splice_nmv import input_digest, COMPONENT_VERSION


def image_bytes(c,fmt='png',view='conjunto'):
    with plt.rc_context({'font.family':'DejaVu Sans','svg.fonttype':'none'}):
        fig=geometry_figure(c,{})
        for artist in list(fig.texts):artist.remove()
        _header(fig,[('EMENDA W POR TALAS | N / M / V',15,'bold'),
                     (c.profile.name+' · '+('com talas internas' if c.include_inner_flange_plates else 'sem talas internas'),11,'normal'),
                     (f'N = {c.N/KGF:+.2f} kgf   M = {c.M/(KGF*1000):+.2f} kgf·m   V = {c.V/KGF:+.2f} kgf',10,'normal'),
                     ('M no eixo forte · V no plano da alma · cotas em mm',9,'normal')])
        lf=c.gap+2*(c.flange_member_end+(c.flange_rows-1)*c.flange_pitch+c.flange_cover_end)
        lw=c.gap+2*(c.web_member_end+(c.web_rows-1)*c.web_pitch+c.web_cover_end)
        lines=[f'F1/F4 · externas: 2 × {lf:g} × {c.flange_outer_width:g} × {c.flange_t:g}',
               *([f'F2/F3/F5/F6 · internas: 4 × {lf:g} × {c.flange_inner_width:g} × {c.flange_t:g}'] if c.include_inner_flange_plates else []),
               f'W1/W2 · alma: 2 × {lw:g} × {c.web_height:g} × {c.web_t:g}',
               f'Mesas · passo {c.flange_pitch:g}; borda perfil {c.flange_member_end:g}; borda tala {c.flange_cover_end:g}',
               f'Alma · {c.web_rows} × {c.web_levels} por ponta; passo {c.web_pitch:g}; vertical {c.web_gauge:g}; bordas {c.web_member_end:g}/{c.web_cover_end:g}',
               f'Folga {c.gap:g}; parafuso Ø{c.db:g}; furo Ø{c.hole_diameter:g}']
        fig.text(.035,.225,'CHAPAS · L × b × t (mm)',fontsize=10,fontweight='bold',color=INK)
        fig.text(.035,.205,'\n'.join(lines),fontsize=9,linespacing=1.5,va='top',color=INK)
        fig.text(.035,.051,'Na face direita: N+ traciona; M+ comprime a mesa superior; V+ aponta para cima.',fontsize=9,color=INK)
        fig.text(.035,.028,'Geometria atual. A verificação resistente está nas tabelas; as duas pontas não somam capacidade.',fontsize=8.5,color=INK)
        fig.text(.965,.01,COMPONENT_VERSION,ha='right',fontsize=8,color=INK)
        # A small action sketch in the header region; signs agree with mechanics().
        ax=fig.add_axes([.68,.885,.27,.10]);ax.set_xlim(0,1);ax.set_ylim(0,1);ax.axis('off')
        ax.plot([.1,.5],[.5,.5],color=INK,lw=4)
        arrow=dict(arrowstyle='->',color=INK,lw=1.4)
        ax.annotate('',(.92,.5),(.51,.5),arrowprops=arrow);ax.text(.85,.57,'N+',color=INK)
        ax.annotate('',(.53,.94),(.53,.52),arrowprops=arrow);ax.text(.56,.87,'V+',color=INK)
        ax.annotate('',(.34,.77),(.34,.23),arrowprops=dict(arrowstyle='->',color=INK,connectionstyle='arc3,rad=.8'))
        ax.text(.14,.82,'M+',color=INK)
        bounds=None
        if view!='conjunto':
            index={'corte':0,'alma':1,'mesa':2}[view]
            fig.canvas.draw();bounds=fig.axes[index].get_tightbbox(fig.canvas.get_renderer()).transformed(fig.dpi_scale_trans.inverted()).expanded(1.06,1.08)
        try:
            b=BytesIO();fig.savefig(b,format=fmt,dpi=150,facecolor='white',bbox_inches=bounds,
                metadata={'Creator':'LRO '+COMPONENT_VERSION,'Description':'input_digest='+input_digest(c)})
            return b.getvalue()
        finally:plt.close(fig)
