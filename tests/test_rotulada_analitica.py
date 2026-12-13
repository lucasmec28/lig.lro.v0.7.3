"""Entradas do cartão Tipo 2, equilíbrios independentes, arquivos e retrocompatibilidade."""
from io import BytesIO
import math
from pathlib import Path
from docx import Document
import pytest
from streamlit.testing.v1 import AppTest

APP=Path(__file__).resolve().parents[1]/'app.py'


def open_card():
    a=AppTest.from_file(str(APP),default_timeout=60).run()
    a.button(key='nav_guide_card_base_plate_pinned').click().run()
    assert not a.exception and not a.error
    return a


def test_tabulated_modes_and_independent_capacities():
    open_card()
    from lro.rotulada_analitica import DEFAULTS,calculate,governing
    from lro.rotulada_componentes import LEGACY
    old={**DEFAULTS,'detail':LEGACY}
    c,r,g=calculate(old)
    assert g is None and r.geometry['case']=='C1'
    assert c.L==pytest.approx(466) and c.B==pytest.approx(200)
    assert r.geometry['sigma']==pytest.approx(150000/(466*200))
    c,r,g=calculate({**old,'axial':-100.})
    assert r.geometry['case']=='T1' and r.geometry['Ft_max']==pytest.approx(25000)
    assert r.geometry['t_required']==pytest.approx(math.sqrt(100000*(100-c.column.tw)/(min(c.column.d,100+1.75*(100-c.column.tw))*250/1.1)))
    assert g['demand']==pytest.approx(100000)
    assert g['resistance']==pytest.approx(138906.724,rel=1e-6)
    pull=next(x for x in r.checks if x.id=='p2_pullout')
    assert pull.demand==25000 and pull.resistance==pytest.approx(75088.,rel=.0001)
    c,r,g=calculate({**old,'path':'Atrito placa–graute','axial':-100.})
    assert governing(r).id=='p2_open_friction' and not governing(r).passed
    c,r,g=calculate({**old,'path':'Atrito placa–graute','shear':75.})
    assert governing(r).id=='bp_shear' and governing(r).ratio==pytest.approx(1.5)
    c,r,g=calculate({**old,'path':'Atrito placa–graute','shear':0.,'axial':0.})
    assert governing(r) is None
    with pytest.raises(ValueError):calculate({**DEFAULTS,'hef':945.})


def test_packaged_controls_reports_and_existing_native_form():
    a=open_card()
    from lro.rotulada_analitica_ui import reports
    a.number_input(key='p2a_axial').set_value(-100.).run()
    assert not a.exception and not a.error
    data=a.session_state['p2a_entradas']
    assert data['axial']==-100
    (short_doc,short_pdf),(full_doc,full_pdf)=reports(data)
    assert short_pdf.startswith(b'%PDF-') and full_pdf.startswith(b'%PDF-')
    d=Document(BytesIO(short_doc))
    assert len(d.tables)==2 and len(d.inline_shapes)==1
    assert '-100' in d.tables[0].cell(3,1).text
    assert any('Variação máxima entre malhas' in p.text for p in d.paragraphs)
    full=Document(BytesIO(full_doc))
    assert any('MITC4' in p.text for p in full.paragraphs)
    assert any(t.cell(0,1).text=='Elementos' for t in full.tables)
    assert len(Document(BytesIO(full_doc))._element.xpath('.//m:oMath'))>=12
    assert len(a.get('download_button'))==6
    a.number_input(key='p2a_hef').set_value(2000.).run()
    assert a.error and not a.get('download_button')
    a.number_input(key='p2a_hef').set_value(300.).run()
    a.radio(key='tipo2_modo').set_value('Opções avançadas e projetos anteriores').run()
    assert not a.exception and a.file_uploader(key='pp_upload')
    a.radio(key='tipo2_modo').set_value('Cálculo analítico · Tipo 2').run()
    assert not a.exception and a.number_input(key='p2a_axial').value==-100.


def test_conclusion_detail_and_reference_equations():
    open_card()
    from lro.rotulada_analitica import DEFAULTS,calculate,conclusion,governing
    from lro.rotulada_componentes import LEGACY
    friction={**DEFAULTS,'path':'Atrito placa–graute'}
    c,r,_=calculate(friction)
    assert c.a2==102 and c.B==202 and c.anchor_washer_side==77
    assert c.anchor_washer_t==pytest.approx(9.525)
    assert conclusion(r).startswith('Atende') and governing(r).ratio==pytest.approx(.6629552319)
    assert not any(x.id in ('p2_breakout','p2_pryout') for x in r.checks)
    assert conclusion(calculate({**friction,'detail':LEGACY})[1])!='Atende à combinação no domínio da ligação'
    assert conclusion(calculate({**friction,'block_l':700.})[1]).startswith('Não atende')
    c,r,g=calculate({**DEFAULTS,'axial':-100.,'shear':0.})
    assert conclusion(r)=='Conclusão condicionada'
    assert any('h₁' in reason for reason in r.geometry['pendencias_tipo2'])
    assert conclusion(calculate({**DEFAULTS,'axial':-100.,'shear':0.,'hef':420.})[1]).startswith('Atende')
    rows={x.id:x for x in r.checks}
    assert rows['p2_strip'].demand==12500.
    w=rows['p2_washer_bending']
    assert w.demand==pytest.approx(25000*(45-26.9)/2)
    assert w.resistance==pytest.approx(math.pi*45*345*9.525**2/(4*1.1))
    at=math.pi/4*(25.4-.9743*25.4/8)**2
    assert rows['p2_steel_n'].resistance==pytest.approx(.65*at*400)
    assert g['ratio']==pytest.approx(.719193571625)
    for sign in (-1,1):
        c,r,_=calculate({**DEFAULTS,'axial':-100.,'shear':sign*22.})
        rows={x.id:x for x in r.checks}
        assert conclusion(r)=='Conclusão condicionada'
        assert rows['p2_breakout'].demand==22000.
        assert rows['p2_steel_v'].demand==11000.
        assert rows['p2_steel_v'].resistance==pytest.approx(.6*.8*.6*at*400)
        assert rows['p2_interaction'].ratio==pytest.approx((rows['p2_cone'].ratio+rows['p2_breakout'].ratio)/1.2)
        assert rows['p2_pryout'].resistance>0 and rows['p2_leading'].resistance>0
        assert governing(r).ratio==pytest.approx(.94966156554)
    with pytest.raises(ValueError, match='20 ≤ fck ≤ 50'):
        calculate({**DEFAULTS,'fc':75.,'grout_fc':150.,'axial':-20.})
    assert conclusion(calculate({**DEFAULTS,'hef':650.,'axial':-20.})[1])=='Conclusão condicionada'


def test_rod_and_perforated_plate_independent_equations():
    open_card()
    from lro.rotulada_analitica import DEFAULTS,calculate,conclusion,governing
    from lro.rotulada_analitica_mc import contents
    area=math.pi*25.4**2/4
    z=25.4**3/6
    f=11000.
    arm=(19.05+9.525/2)/2
    sigma=25000/area+f*arm/z
    ratio=(sigma/225.)**2+(f/area/135.)**2
    bn=202-2*47
    for sign in (-1,1):
        inp={**DEFAULTS,'axial':-100.,'shear':sign*22.,'hef':420.}
        c,r,cone=calculate(inp)
        rows={x.id:x for x in r.checks}
        assert rows['p2_rod_bending'].ratio==pytest.approx(ratio)
        assert rows['p2_plate_net'].resistance==pytest.approx(.6*400*(220-2*47)*19.05/1.35)
        agv=59*19.05
        anv=(59-47/2)*19.05
        ant=(50-47/2)*19.05
        assert rows['p2_plate_block_1'].resistance==pytest.approx((min(.6*400*anv,.6*250*agv)+.5*400*ant)/1.35)
        moment=22000*(19.05+9.525*.75)
        assert rows['p2_plate_section'].demand==pytest.approx(22000/(bn*19.05)+6*moment/(bn*19.05**2))
        assert conclusion(r)=='Atende à combinação no modelo complementar de N e V'
        assert not r.geometry['pendencias_tipo2']
        assert rows['p2_panel'].ratio==pytest.approx(172.3553885*1.10/250,rel=1.e-6)
        assert any('distribuição bidimensional' in page[0][1] for page in contents(inp,c,r,cone,False))
        assert any('Caminho do corte' in page[0][1] for page in contents(inp,c,r,cone,False))
    _,r,_=calculate({**DEFAULTS,'axial':0.,'shear':0.})
    assert governing(r) is None and conclusion(r)=='Sem solicitação'
    _,r,_=calculate({**DEFAULTS,'axial':0.,'shear':22.})
    assert governing(r) is not None and conclusion(r)=='Conclusão condicionada'


def test_actual_block_length_and_washer_without_shear():
    open_card()
    from lro.rotulada_analitica import DEFAULTS,calculate,conclusion
    inp={**DEFAULTS,'path':'Atrito placa–graute','axial':-100.,'shear':0.,'hef':420.}
    _,r,_=calculate(inp)
    assert conclusion(r).startswith('Atende')
    g=r.geometry['montagem_tipo2']
    assert g['min_h']==900 and g['min_b']==422 and g['h1']==465
    assert g['tip']==pytest.approx(420+(1+1.012)*25.4)
    rows={x.id:x for x in r.checks}
    assert rows['p2_washer_bending'].demand==pytest.approx(25000*(45-26.9)/2)
    assert 'p2_washer_punch' in rows and not any(k.startswith('p2_plate_') for k in rows)
    _,r,_=calculate({**inp,'block_l':1100.,'block_h':950.})
    ab=next(x for x in r.checks if x.id=='p2_geom_Ab')
    assert not ab.passed and ab.demand==1100. and ab.resistance==950.
    assert conclusion(r).startswith('Não atende')
    for bad in ({'weld':0.},{'hef':900.},{'block_l':10**400},{'project':chr(0)},{'axial':float('nan')}):
        with pytest.raises(ValueError):calculate({**inp,**bad})


def test_small_and_large_profiles_and_service_path():
    ui=open_card()
    from lro.rotulada_analitica import DEFAULTS,calculate,conclusion
    assert any('Faixa geométrica' in item.value for item in ui.caption)
    assert any('Dimensões mínimas' in item.value for item in ui.caption)
    _,r,_=calculate({**DEFAULTS,'profile':'W 150 x 13,0','shear':0.,'axial':-100.})
    assert conclusion(r).startswith('Não atende')
    assert not any(x.id=='p2_union' for x in r.checks)
    c,r,_=calculate({**DEFAULTS,'profile':'W 200 x 31,3','shear':4.,'axial':30.})
    assert c.washer_clearance>5 and r.geometry['montagem_tipo2']['clearance']<5
    assert any(x.id=='p2_geom_toe' and not x.passed for x in r.checks)
    assert not any(x.id=='p2_plate_section' for x in r.checks)
    inp={**DEFAULTS,'profile':'W 310 x 52,0'}
    _,r,_=calculate({**inp,'shear':4.,'axial':30.})
    assert conclusion(r)=='Conclusão condicionada'
    _,r,_=calculate({**inp,'shear':125.,'axial':700.})
    failed={x.id for x in r.checks if not x.passed}
    assert {'p2_plate_section','p2_rod_bending','p2_union','p2_breakout'}<=failed
    assert conclusion(r).startswith('Não atende')


def test_actual_nut_tolerance_and_minimums_of_table_18():
    open_card()
    from lro.rotulada_analitica import DEFAULTS,calculate,conclusion
    # A 415 mm nominal embedment only reaches h1 with the taller nuts.
    c,r,_=calculate({**DEFAULTS,'hef':415.})
    g=r.geometry['montagem_tipo2']
    assert g['tip_min']==pytest.approx(415+25.4*(1+.956))
    assert g['tip_min']<465<g['tip']
    assert g['thread_bottom']==math.ceil(25.4*(1+1.012))
    assert g['bar']==12.5 and g['spacing']==125
    assert g['da']==pytest.approx((g['tip_min']-.5*(g['thread_bottom']+25.4))/2)
    assert conclusion(r)=='Conclusão condicionada'
    assert any('h₁' in reason for reason in r.geometry['pendencias_tipo2'])
    c,r,_=calculate({**DEFAULTS,'hef':416.})
    assert conclusion(r).startswith('Atende')
    assert r.geometry['montagem_tipo2']['tip_min']>=465


def test_model_sensitivity_and_missing_solver_block_a_positive_result(monkeypatch):
    open_card()
    from lro.rotulada_analitica import DEFAULTS,calculate,conclusion
    from lro import rotulada_painel as rp
    inp={**DEFAULTS,'profile':'W 200 x 15,0','bolt':'7/8"','axial':30.,'shear':4.,'hef':440.}
    c,r,_=calculate(inp)
    assert r.geometry['painel_tipo2']['delta']>rp.LIMIT
    assert 'p2_panel' not in {row.id for row in r.checks}
    assert conclusion(r)=='Conclusão condicionada'
    assert any('malha' in reason for reason in r.geometry['pendencias_tipo2'])
    def unavailable(*args):
        raise RuntimeError('solver')
    monkeypatch.setattr(rp,'panel',unavailable)
    c,r,_=calculate({**DEFAULTS,'hef':420.})
    assert conclusion(r)=='Conclusão condicionada'
    assert any('indisponível' in reason for reason in r.geometry['pendencias_tipo2'])
    assert 'p2_plate_section' in {row.id for row in r.checks}
    assert 'painel_tipo2' not in r.geometry
    _,r,_=calculate({**DEFAULTS,'path':'Atrito placa–graute'})
    assert conclusion(r).startswith('Atende') and 'painel_tipo2' not in r.geometry


def test_panel_signed_loads_pressure_and_equilibrium():
    open_card()
    from lro.rotulada_analitica import DEFAULTS,calculate
    for axial in (0.,150.,-100.):
        outputs=[]
        for sign in (-1,1):
            c,r,_=calculate({**DEFAULTS,'axial':axial,'shear':sign*22.})
            detail=r.geometry['painel_tipo2']
            pressure=[row for row in r.checks if row.id=='p2_plate_pressure']
            if axial:
                area=466*202-math.pi*45**2 if axial>0 else 4*77**2-math.pi*45**2
                assert pressure[0].demand==pytest.approx(1000*abs(axial)/area)
            else:
                assert not pressure
            for level in detail['levels']:
                assert level['error']<1.e-7
                n=level['n']
                hole=4*n*(45/2)**2*math.tan(math.pi/(4*n))
                area=466*202-4*hole if axial>=0 else 4*(77**2-hole)
                assert level['pressure']==pytest.approx(1000*axial/area)
            w=detail['worst']
            assert w['vm']==pytest.approx(math.sqrt(w['sx']**2-w['sx']*w['sy']+w['sy']**2+
                                                    3*(w['tau']**2+w['transverse']**2)))
            assert w['vm']==max(max(v['peaks']) for v in detail['levels'])
            outputs.append(w['vm'])
        assert outputs[1]==pytest.approx(outputs[0])
        _,r,_=calculate({**DEFAULTS,'axial':2*axial,'shear':44.})
        assert r.geometry['painel_tipo2']['worst']['vm']==pytest.approx(2*outputs[0])


def test_membrane_affine_patch_and_rigid_body_on_a_skew_cell():
    open_card()
    import numpy as np
    from lro.rotulada_painel import _operators
    xy=np.array([[[0.,0.],[4.,1.],[5.,3.],[1.,4.]]])
    x,y=xy[0].T
    uv=np.column_stack([5+2*x-3*y,-7+4*y+6*x]).ravel()
    rigid=np.column_stack([1+2*x+3*y,-2*np.ones(4),-3*np.ones(4)]).ravel()
    for N,det,m,b,q in _operators(xy):
        assert det[0]>0 and N.sum()==pytest.approx(1.)
        np.testing.assert_allclose(m[0]@uv,[2.,4.,3.],atol=1.e-12)
        np.testing.assert_allclose(b[0]@rigid,0.,atol=1.e-12)
        np.testing.assert_allclose(q[0]@rigid,0.,atol=1.e-12)


def test_plate_against_independent_cylindrical_cantilever_solution():
    open_card()
    import numpy as np
    from lro.rotulada_painel import _operators,_solve,D,GS
    # Exact continuum: strip of width B, pure moment M at x=L, y rotations
    # suppressed. Repeat with a tip force, checking the shear-deflection term.
    L,B,tp,M,F=600.,100.,18.,15000.,1000.
    n=40
    xy=np.array([(i*L/n,y) for i in range(n+1) for y in (0.,B)])
    el=np.array([(2*i,2*i+2,2*i+3,2*i+1) for i in range(n)])
    kb=np.zeros((n,12,12))
    for _,det,_,b,q in _operators(xy[el]):
        kb+=((b.transpose(0,2,1)@D@b)*(tp**3/12)+(q.transpose(0,2,1)@q)*(GS*tp))*det[:,None,None]
    fixed=np.zeros((len(xy),3),bool)
    fixed[:2]=True
    fixed[:,2]=True
    rhs=np.zeros((len(xy),3,2))
    rhs[-2:,1,0]=-M/2
    rhs[-2:,0,1]=F/2
    w,reac=_solve(el,kb,fixed,rhs)
    EI=B*tp**3/12*(200000/(1-.30**2))
    assert w[-1,3,0]==pytest.approx(M*L**2/(2*EI),rel=1.e-8)
    assert w[-1,3,1]==pytest.approx(F*L**3/(3*EI)+F*L/(5/6*(200000/2.6)*tp*B),rel=2.e-4)
    assert sum(reac[:,0,1])==pytest.approx(-F)
    assert sum(reac[:,1,0])==pytest.approx(M)
