"""Dimensioned three-view drawing tied to the five signed input actions."""
from io import BytesIO
import matplotlib.pyplot as plt
from .w_splice_drawing import _figure as geometry_figure, _header, INK
from .w_splice_biaxial import input_digest


def _figure(c):
    fig=geometry_figure(c,{})
    for artist in list(fig.texts):artist.remove()
    _header(fig,[('EMENDA W POR TALAS | N / M forte / M fraco / V alma / V mesas',14,'bold'),
                 (c.project+' · '+c.profile.name,10,'normal'),
                 (f'N = {c.N/1000:+.3f} kN   M forte = {c.M/1e6:+.3f} kN·m   M fraco = {c.M_weak/1e6:+.3f} kN·m',10,'normal'),
                 (f'V alma = {c.V/1000:+.3f} kN   V mesas = {c.V_flange/1000:+.3f} kN · ações simultâneas já majoradas',10,'normal')])
    lf=c.gap+2*(c.flange_member_end+(c.flange_rows-1)*c.flange_pitch+c.flange_cover_end)
    lw=c.gap+2*(c.web_member_end+(c.web_rows-1)*c.web_pitch+c.web_cover_end)
    labels=[f'W1/W2: 2 × {lw:g} × {c.web_height:g} × {c.web_t:g} mm',
            f'F1/F4: 2 × {lf:g} × {c.flange_outer_width:g} × {c.flange_t:g} mm']
    if c.include_inner_flange_plates:
        labels.append(f'F2/F3/F5/F6: 4 × {lf:g} × {c.flange_inner_width:g} × {c.flange_t:g} mm')
    labels += [f'Mesas: p = {c.flange_pitch:g}; bordas perfil/tala = {c.flange_member_end:g}/{c.flange_cover_end:g}',
               f'Alma: p = {c.web_pitch:g}; g = {c.web_gauge:g}; bordas = {c.web_member_end:g}/{c.web_cover_end:g}',
               f'Folga entre perfis = {c.gap:g}; parafuso Ø{c.db:g}; furo Ø{c.hole_diameter:g} · cotas em mm']
    fig.text(.035,.223,'CHAPAS E FURAÇÃO',fontsize=10,fontweight='bold',color=INK)
    fig.text(.035,.204,'\n'.join(labels),fontsize=8.8,linespacing=1.5,va='top',color=INK)
    fig.text(.035,.055,'N positivo: tração. N negativo: compressão. Eixos locais: x ao longo da barra; y na alma; z na largura da mesa.',fontsize=8.5,color=INK)
    fig.text(.035,.034,'Talas contínuas; grupos das duas pontas em série. O desenho representa as entradas e não constitui aprovação resistente.',fontsize=8.5,color=INK)
    fig.text(.035,.013,'Modelo de distribuição elástico adotado; cinco ações simultâneas. Verificações biaxiais em revisão · WS-BI-R01.',fontsize=8.5,color=INK)
    # Eixos nas duas vistas: acrescentados sem deslocar cotas de geometria.
    for ax,label in ((fig.axes[1],'y · alma'),(fig.axes[2],'z · mesa')):
        ax.annotate('x · barra',xy=(.9,.04),xytext=(.69,.04),xycoords='axes fraction',
                    arrowprops=dict(arrowstyle='->',color=INK),fontsize=7,color=INK)
        ax.annotate(label,xy=(.98,.13),xytext=(.98,.025),xycoords='axes fraction',
                    arrowprops=dict(arrowstyle='->',color=INK),fontsize=7,color=INK,rotation=90)
    return fig


def image_bytes(c,fmt='png'):
    with plt.rc_context({'font.family':'DejaVu Sans','svg.fonttype':'none'}):
        fig=_figure(c)
        try:
            b=BytesIO()
            fig.savefig(b,format=fmt,dpi=150,facecolor='white',
                        metadata={'Creator':'LRO WS-BI-R01','Description':'input_digest='+input_digest(c)})
            return b.getvalue()
        finally:plt.close(fig)
