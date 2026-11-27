"""Full-depth pinned end plate: declared nominal V/N model, EP-NV-R01.

Project criterion confirmed on 2026-11-27: V in web and web welds; N in
the full beam section. N is shared by the web/flanges in proportion to area.
This module does not establish a moment-rotation curve or add rotation forces.
"""
from dataclasses import asdict
import math
from .models import STEELS, BOLTS
from .engine import bolt_shear, plate_ltb
from .local_checks import grip_factor, web_shear
from .column_checks import crippling_point
from .end_plate_prying import available_tension, flexible_plate, tributary_widths

REVISION = 'endplate-full-depth-nominal-nv-r02-20261127'
NBR = 'ABNT NBR 8800:2024, versão corrigida 2025'
CRITERION = ('Modelo nominal adotado: V integral na alma e nas soldas da alma; '
             'N na seção completa, distribuído entre alma e mesas proporcionalmente às áreas. '
             'Chapa soldada continuamente à alma e às duas mesas. Ações estáticas já majoradas.')
SCOPE = ('Verificações de resistência no modelo nominal V/N declarado. '
         'A adoção como rótula na análise estrutural segue NBR 6.1.2.3, a critério do responsável. '
         'Não se calcula curva momento–rotação nem forças adicionais provocadas pela rotação.')
G1, G2, E = 1.1, 1.35, 200000.


def summary(rows):
    from dataclasses import replace
    groups=[
        ('Parafusos — interação N/V',('bolts',)),
        ('Chapa e parafusos — alavanca',('prying_plate',)),
        ('Coluna e parafusos — alavanca',('prying_column',)),
        ('Soldas da alma e metal-base',('weld_web','base_web')),
        ('Soldas das mesas e metal-base',('weld_flanges','base_flanges')),
        ('Viga — seção completa sob N e alma sob V',('beam_axial','beam_shear','beam_nv')),
        ('Contato dos parafusos nos furos',('bearing_plate','bearing_column')),
        ('Chapa — cisalhamento, rasgamento e flexão',('plate_shear','plate_block','plate_flexure')),
        ('Apoio — alma da coluna e contato',('column_yield','column_crippling','contact')),
    ]
    out=[]
    for name,keys in groups:
        members=[r for r in rows if r.id in tuple('epnv_'+k for k in keys)]
        if not members:continue
        active=[r for r in members if r.applicable] or members
        winner=max(active,key=lambda r:r.ratio)
        out.append(replace(winner,name=name,variables=winner.variables+' Governante: '+winner.name+
                           '. Componentes: '+'; '.join(r.name+' (índice '+format(r.ratio,'.5g')+')' for r in members)))
    return out


def section_shares(c, N):
    """Full catalog area is conserved, including material in root fillets."""
    b = c.beam
    Af = b.bf*b.tf
    Aw = b.area-2*Af
    if Aw <= 0:
        raise ValueError('Área total incompatível com as áreas das mesas.')
    return dict(area=b.area, flange_area=Af, web_area=Aw,
                N_flange=N*Af/b.area, N_web=N*Aw/b.area)


def row_areas(c):
    """Symmetric tributary bands; web/root area spread between flange faces.

    The explicit nominal load path assigns the flange axial forces to the
    adjacent end rows. It does not quietly assume equal bolt tension when
    the beam's flange forces dominate its axial resistance.
    """
    b=c.beam
    bounds=[-c.ext_top]+[(a+d)/2 for a,d in zip(c.rows,c.rows[1:])]+[b.d+c.ext_bottom]
    web_area=b.area-2*b.bf*b.tf
    def overlap(lo,hi,a,d):return max(0., min(hi,d)-max(lo,a))
    result=[]
    for lo,hi in zip(bounds,bounds[1:]):
        A=b.bf*(overlap(lo,hi,0.,b.tf)+overlap(lo,hi,b.d-b.tf,b.d))
        A+=web_area*overlap(lo,hi,b.tf,b.d-b.tf)/(b.d-2*b.tf)
        result.append(A)
    return result


def calculate(c,V,N,M,case):
    from .end_plate import PinnedEndPlateCheck
    rows=[]
    def add(key,name,sd,rd,unit,ref,eq,sub,variables=''):
        rows.append(PinnedEndPlateCheck('epnv_'+key,name,sd,rd,unit,ref,eq,sub,variables,case))
    b,s=c.beam,c.support
    sb,sc,sp=(STEELS[k] for k in (c.beam_steel,c.support_steel,c.plate_steel))
    count=c.count;Vabs=abs(V);T=max(N,0.);C=max(-N,0.)
    share=section_shares(c,N)
    areas=row_areas(c)
    normal_rows=[T*A/b.area for A in areas]
    bolt_tensions=[F/2 for F in normal_rows]
    vbolt=Vabs/count
    Ab=math.pi*c.db**2/4
    Ft=.75*Ab*BOLTS[c.bolt]/G2
    Fv=bolt_shear(c.db,BOLTS[c.bolt],c.threads)*grip_factor(c.tp+s.tf,c.db)
    Ft_available=available_tension(Ft,Fv,vbolt)
    Tb=max(bolt_tensions)
    eta=(Tb/Ft)**2+(vbolt/Fv)**2
    add('bolts','Parafusos — tração e cisalhamento simultâneos',eta,1.,'—',NBR+', 6.3.3.1–6.3.3.4',
        '(Ft,0,Sd/Ft,Rd)²+(Fv,Sd/Fv,Rd)² ≤ 1',
        f'Ft,0,Sd,max={Tb:.6g} N; Fv,Sd={vbolt:.6g} N; Ft,Rd={Ft:.6g} N; Fv,Rd={Fv:.6g} N; η={eta:.6g}',
        'Tração por linha conforme bandas tributárias da seção da viga; V uniforme no grupo. Efeito alavanca incluído nas duas verificações acopladas de chapa e parafusos abaixo.')
    prying={}
    for key,t,fu,tw,width,label in [('plate',c.tp,sp.fu,b.tw,c.bp,'Chapa'),('column',s.tf,sc.fu,s.tw,s.bf,'Mesa da coluna')]:
        arm=(c.gauge-tw)/2
        ps=tributary_widths(c.rows,-c.ext_top,b.d+c.ext_bottom,arm)
        out=[]
        for i,(force,p) in enumerate(zip(bolt_tensions,ps)):
            out.append(flexible_plate(tension=force,available_bolt_tension=Ft_available,
                       b=arm,a=(width-c.gauge)/2,p=p,hole=c.dh,diameter=c.db,fu=fu))
        prying[key]=[asdict(x) for x in out]
        if any(not x.bolt_adequate for x in out):
            # The actual finite overload remains a resistant failure, not infinity.
            add('prying_'+key,label+' e parafusos — alavanca: parafuso insuficiente',eta,1.,'—',
                NBR+', 6.3.3.4 e 6.3.5.2–6.3.5.4','(Ft,0,Sd/Ft,Rd)²+(Fv,Sd/Fv,Rd)² ≤ 1; beta ≥ 0',
                f'Ft,0,Sd={Tb:.6g}; Ft,Rd disponível={Ft_available:.6g}; beta negativo.',
                'Parafuso insuficiente antes da alavanca. A falha independente da interação permanece válida; aumentar somente a chapa não resolve.')
        else:
            req=max(x.flexible_minimum for x in out)
            worst=max(range(len(out)),key=lambda i:out[i].flexible_minimum)
            x=out[worst]
            add('prying_'+key,label+' e parafusos — alavanca',req,t,'mm',NBR+', 6.3.5.2–6.3.5.4',
                't ≥ √[4(b−0,5db)Ft,0,Sd γa1 / (p fu (1+delta alpha))]',
                f'Linha {worst+1}: b={arm:.6g}; p={x.p:.6g}; delta={x.delta:.6g}; beta={x.beta}; alpha={x.alpha}; tmin={req:.6g}',
                'Método de placa flexível com efeito alavanca implícito. Ft,Rd disponível=Ft,Rd√[max(0;1−(Fv,Sd/Fv,Rd)²)]. A espessura de alavanca nula é apenas referência, não exigência adicional.')
    # Independent web/flange legs, each with its own useful lengths and throats.
    ww,wf=c.weld,c.flange_weld_size
    root=max(0.,(b.d-2*b.tf-b.clear)/2)
    Lweb=b.clear-2*ww
    inner=(b.bf-b.tw)/2-root
    Louter=b.bf-2*wf
    Linner=max(0.,inner-2*wf)
    wouter=min(wf,c.overhang,Louter/4)
    winner=min(wf,Linner/4)
    gw=min(ww,Lweb/4)/math.sqrt(2)
    Afw=(wouter*Louter+2*winner*Linner)/math.sqrt(2)
    Aww=2*gw*Lweb
    Nw,Nf=share['N_web'],share['N_flange']
    add('weld_web','Soldas da alma — V e parcela de N',math.hypot(V,Nw),.6*c.fw*Aww/G2,'N',NBR+', 6.2.5 e Tabela 9',
        'R=√(V²+Nw²); Rw,Rd=0,6 fw · 2(wcalc,alma/√2)Lw / γw2',
        f'Nw={Nw:.6g}; V={V:.6g}; walma={ww:.6g}; wcalc,alma={gw*math.sqrt(2):.6g}; Lw={Lweb:.6g}; Aw={Aww:.6g}',
        'V integral nos dois filetes da alma; Nw=N(A−2bf tf)/A. Sem ganho direcional da resistência da solda.')
    add('weld_flanges','Soldas das mesas — parcela de N',abs(Nf),.6*c.fw*Afw/G2,'N',NBR+', 6.2.5 e Tabela 9',
        'Nf=N bf tf/A; Rw,Rd=0,6 fw Aw,mesa/γw2',
        f'Nf por mesa={Nf:.6g}; wmesas={wf:.6g}; Aw por mesa={Afw:.6g}; Lext={Louter:.6g}; Lint por lado={Linner:.6g}; wcalc,ext={wouter:.6g}; wcalc,int={winner:.6g}',
        'Mesmo esforço e resistência em cada uma das duas mesas. Filetes externo e internos contínuos; comprimentos úteis descontam 2w em cada segmento. NBR 6.2.6.2.3: wcalc=min(w;L/4) em cada trecho. Mesas não recebem V no modelo adotado.')
    base_web=min(.6*sb.fy*b.tw*Lweb/G1,.6*sb.fu*b.tw*Lweb/G2,
                 .6*sp.fy*2*c.tp*Lweb/G1,.6*sp.fu*2*c.tp*Lweb/G2)
    add('base_web','Metal-base junto às soldas da alma',math.hypot(V,Nw),base_web,'N',NBR+', 6.2.5, 6.5.5',
        'R ≤ min(0,6 fy Ag/γa1; 0,6 fu An/γa2)',
        f'R={math.hypot(V,Nw):.6g}; Aweb={b.tw*Lweb:.6g}; Achapa={2*c.tp*Lweb:.6g}',
        'Resultante comparada conservadoramente à resistência ao cisalhamento; alma única e dois caminhos na chapa, sem furos nos caminhos junto à solda.')
    base_flange=min(sb.fy*b.bf*b.tf/G1,sb.fu*b.bf*b.tf/G2,
                    .6*sp.fy*c.tp*(Louter+2*Linner)/G1,.6*sp.fu*c.tp*(Louter+2*Linner)/G2)
    add('base_flanges','Metal-base junto às soldas das mesas',abs(Nf),base_flange,'N',NBR+', 6.5.3–6.5.5',
        'Nf ≤ min(fyb Af/γa1; fub Af/γa2; 0,6 fyp Ap/γa1; 0,6 fup Ap/γa2)',
        f'Nf={Nf:.6g}; Af={b.bf*b.tf:.6g}; Ap={c.tp*(Louter+2*Linner):.6g}',
        'Uma mesa por verificação; ambas são idênticas sob axial centrado. Sem contribuição de cortante nas mesas.')
    # Beam: full-section axial stress, shear exclusively in the web.
    Nr=sb.fy*b.area/G1
    if N>0:Nr=min(Nr,sb.fu*b.area/G2)
    add('beam_axial','Viga — axial na seção completa',abs(N),Nr,'N',NBR+', 6.5.3 e 6.5.4',
        '|N| ≤ fy A/γa1; em tração também N ≤ fu A/γa2',f'A={b.area:.6g}; N={N:.6g}; NRd={Nr:.6g}',
        'Seção local sem furos. Instabilidade global da barra comprimida permanece na análise estrutural.')
    Vr,Cv=web_shear(b.clear,b.tw,sb.fy)
    add('beam_shear','Viga — cisalhamento da alma',Vabs,Vr,'N',NBR+', 5.4.3',
        'VRd=0,6 fy h tw Cv/γa1',f'h={b.clear:.6g}; tw={b.tw:.6g}; Cv={Cv:.6g}; VRd={Vr:.6g}')
    eq=math.hypot(N/b.area,math.sqrt(3)*1.5*V/(b.clear*b.tw))
    add('beam_nv','Viga — interação local de N e V',eq,sb.fy/G1,'MPa',NBR+', 6.1.1.3; tensões elásticas e critério de von Mises',
        'σeq=√[(N/A)²+3(1,5V/(h tw))²] ≤ fy/γa1',
        f'N/A={N/b.area:.6g}; τmax={1.5*V/(b.clear*b.tw):.6g}; σeq={eq:.6g}',
        'Axial uniforme na seção completa, cisalhamento na alma. Comparação elástica conservadora sem reserva plástica.')
    # Plate and support: every bolt bearing capacity, plus physical plate cuts.
    for key,t,fy,fu,edge,label in [('plate',c.tp,sp.fy,sp.fu,min(c.rows[0]+c.ext_top,b.d+c.ext_bottom-c.rows[-1]),'Chapa'),
                                  ('column',s.tf,sc.fy,sc.fu,None,'Mesa da coluna')]:
        lc=c.pitch-c.dh
        if edge is not None:lc=min(lc,edge-c.dh/2)
        Rd=min(1.2*lc*t*fu,2.4*c.db*t*fu)/G2
        add('bearing_'+key,label+' — contato e rasgamento nos furos',vbolt,Rd,'N',NBR+', 6.3.3.3',
            'Fc,Rd=min(1,2 lc t fu;2,4 db t fu)/γa2',f'lc={lc:.6g}; t={t:.6g}; Fc,Rd={Rd:.6g}',
            'Menor capacidade individual aplicada a todos os parafusos. Coluna contínua, sem borda longitudinal próxima.')
    Ag=2*c.hp*c.tp;An=2*(c.hp-c.n*c.dn)*c.tp
    plate_v=min(.6*sp.fy*Ag/G1,.6*sp.fu*An/G2)
    add('plate_shear','Chapa — cisalhamento bruto e líquido',Vabs,plate_v,'N',NBR+', 6.5.5',
        'VRd=min(0,6 fy Ag/γa1;0,6 fu An/γa2)',f'Ag={Ag:.6g}; An={An:.6g}; VRd={plate_v:.6g}',
        'Duas seções verticais atravessando as linhas de parafusos; dedução dos furos físicos da chapa.')
    blocks=[]
    eh=(c.bp-c.gauge)/2
    for n in range(1,c.n+1):
        L=min(c.rows[0]+c.ext_top,b.d+c.ext_bottom-c.rows[-1])+(n-1)*c.pitch
        agv=2*L*c.tp;anv=2*(L-(n-.5)*c.dn)*c.tp;ant=2*(eh-c.dn/2)*c.tp
        rd=min(.6*sp.fu*anv,.6*sp.fy*agv)/G2+.5*sp.fu*ant/G2
        sd=Vabs*n/c.n
        blocks.append((sd/rd,sd,rd,n,agv,anv,ant))
    _,sd,rd,n,agv,anv,ant=max(blocks)
    add('plate_block','Chapa — colapso por rasgamento',sd,rd,'N',NBR+', 6.5.6',
        'Rd=[min(0,6 fu Anv;0,6 fy Agv)+0,5 fu Ant]/γa2',
        f'Bloco {n} linhas: Sd={sd:.6g}; Agv={agv:.6g}; Anv={anv:.6g}; Ant={ant:.6g}; Rd={rd:.6g}',
        'Envoltória dos blocos parciais e completo, duas laterais; Cts=0,5 conservador. Simetria permite ambos os sinais de V.')
    arm=(c.gauge-b.tw)/2
    Mn,lam=plate_ltb(c.hp,c.tp,arm,sp.fy,Cb=1.)
    Mr=2*Mn/G1;Md=Vabs*arm
    # Strong-axis strip check is conservative: no flange restraint credit.
    eta_vm=(Vabs/(.6*sp.fy*Ag/G1))**2+(Md/Mr)**2
    add('plate_flexure','Chapa — flexão e cortante no plano',eta_vm,1.,'—',
        NBR+', 6.5.5; complemento AISC 360-16 F11 e Manual, Eq.10-5; γa1 NBR',
        '(V/VRd,escoamento)²+(M/MRd)² ≤ 1; M=|V|(g−tw)/2',
        f'M={Md:.6g}; MRd={Mr:.6g}; λ={lam:.6g}; Cb=1; η={eta_vm:.6g}',
        'Duas faixas laterais; resistência nominal F11 dividida por γa1. Sem ganho do travamento pelas mesas. Flexão fora do plano sob tração contemplada no componente chapa/parafusos com alavanca.')
    # Local column demands. Conservative end condition, no root-radius credit.
    ry=1.1*(2.5*s.tf+c.hp)*sc.fy*s.tw/G1
    add('column_yield','Coluna — escoamento local da alma',abs(N),ry,'N',NBR+', 5.7.3.2(b)',
        '|N| ≤ 1,10(2,5k+ln) fy tw/γa1',f'k=tf={s.tf:.6g}; ln=hp={c.hp:.6g}; Rd={ry:.6g}',
        'Axial aplicado na mesa, centrado na alma da coluna; condição conservadora de extremidade.')
    add('column_crippling','Coluna — enrugamento da alma',C,crippling_point(s.tw,s.tf,sc.fy),'N',NBR+', 5.7.4.2(b)',
        'C ≤ 0,33 tw² √(E fy tf/tw)/γa1',f'C={C:.6g}; tw={s.tw:.6g}; tf={s.tf:.6g}',
        'Somente compressão. Limite conservador sem crédito ao comprimento carregado.')
    contact_area=b.area
    add('contact','Chapa e coluna — contato em compressão',C,1.8*min(sp.fy,sc.fy)*contact_area/G2,'N',
        NBR+', 6.6.2','CRd=1,8 Acontato min(fyp;fyc)/γa2',
        f'Acontato={contact_area:.6g}; C={C:.6g}',
        'Especificação de fabricação para compressão: faces usinadas e ajustadas para contato. Área limitada à projeção da seção da viga, sem espalhamento. A viga transmite N à chapa pelas soldas verificadas.')
    actions=dict(V=V,N=N,M=0.,bolt_tension=Tb,bolt_tensions=bolt_tensions,bolt_shear=vbolt,
                 T=T,C=C,calculation_nb=count,detail_nb=count,effective_bp=c.bp,
                 section_shares=share,row_areas=areas,normal_rows=normal_rows,
                 prying=prying,weld_web_area=Aww,weld_flange_area=Afw,
                 weld_web_leg=ww,weld_flange_leg=wf,
                 weld_web_length=Lweb,weld_flange_outer=Louter,weld_flange_inner=Linner,
                 tp_required=max((x['flexible_minimum'] or 0.) for x in prying['plate']),
                 column_tf_required=max((x['flexible_minimum'] or 0.) for x in prying['column']))
    return rows,actions
