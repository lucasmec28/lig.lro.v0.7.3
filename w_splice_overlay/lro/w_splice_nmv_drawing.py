"""Current three-action geometry; every view shares the canonical input."""
from io import BytesIO
import matplotlib.pyplot as plt
from matplotlib.transforms import Bbox
from textwrap import wrap
from .models import KGF
from .w_splice_drawing import _figure as geometry_figure, _header, INK
from .w_splice_bolts import bolt_size_label
from .w_splice_nmv import input_digest, evaluate, COMPONENT_VERSION, STATUS


def maximum_index(result):
    """Only completed, loaded checks participate in the displayed maximum."""
    strength = result.get('summary', {})
    candidates = []
    if strength.get('governing_utilization') is not None and any(
            row['status'] != 'NOT_APPLICABLE' for row in result.get('checks', [])):
        candidates.append((strength['governing_utilization'], 'ELU · ' + strength['governing_label']))
    slip = result.get('slip', {}).get('governing_check')
    if slip and slip['status'] != 'NOT_APPLICABLE':
        candidates.append((slip['utilization'], 'ELS · Deslizamento · ' + slip['group']))
    return max(candidates, key=lambda item: item[0], default=(None, ''))


def ratio_text(value):
    if value is None:
        return 'sem índice calculado'
    text = f'{value:.3f}'.replace('.', ',')
    if text == '1,000' and value > 1:
        return '> 1,000'
    return text


def image_bytes(c,fmt='png',view='conjunto',result=None):
    digest = input_digest(c)
    if result is None or result.get('input_digest') != digest:
        result = evaluate(c)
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
               f'Folga {c.gap:g}; parafuso Ø{bolt_size_label(c.db)}; furo Ø{c.hole_diameter:g} mm']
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
        bounds=fig.bbox_inches
        if view!='conjunto':
            index={'corte':0,'alma':1,'mesa':2}[view]
            for i, axis in enumerate(fig.axes):
                axis.set_visible(i == index)
            for artist in fig.texts:
                artist.set_visible(False)
            fig.canvas.draw();bounds=fig.axes[index].get_tightbbox(fig.canvas.get_renderer()).transformed(fig.dpi_scale_trans.inverted()).expanded(1.06,1.08)
        # Reserve physical space below the actual viewport, including enlarged detail views.
        width = max(bounds.width, 5.3)
        left = (bounds.x0 + bounds.x1 - width) / 2
        value, governing = maximum_index(result)
        heading = 'Índice máximo de utilização: ' + ratio_text(value)
        if value is not None:
            percent = f'{100*value:.1f}'.replace('.', ',')
            if percent == '100,0' and value > 1:
                percent = '> 100,0'
            heading += ' (' + percent + '%)'
        color = '#176146' if result['status']=='LOCAL_CHECKS_PASS_WITHIN_SCOPE' else '#983429' if (
            result['status'] in ('VERIFIED_SUBCHECK_FAIL','SERVICE_SLIP_FAILURE','DETAIL_FAIL',
                                 'INVALID_GEOMETRY','INVALID_INPUT','NUMERICAL_FAILURE')) else '#805600'
        detail = wrap(governing, width=max(35,int(width*11))) if governing else []
        footer_height = .53 + .18 * len(detail)
        x, y = left + .15, bounds.y0 - .08
        for line, size, weight in [(heading, 13, 'bold'), (STATUS[result['status']], 9, 'bold'),
                                   *((line, 9, 'normal') for line in detail)]:
            fig.text(x/fig.get_figwidth(),y/fig.get_figheight(),line,va='top',fontsize=size,
                     fontweight=weight,color=color)
            y -= .24 if size == 13 else .18
        bounds = Bbox.from_extents(left,bounds.y0-footer_height,left+width,bounds.y1)
        try:
            b=BytesIO();fig.savefig(b,format=fmt,dpi=150,facecolor='white',bbox_inches=bounds,
                metadata={'Creator':'LRO '+COMPONENT_VERSION,'Description':'input_digest='+input_digest(c)})
            return b.getvalue()
        finally:plt.close(fig)
