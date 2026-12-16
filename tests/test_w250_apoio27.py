"""Regressões de contato, recálculo, variações do fuste e exportações R31."""
from copy import deepcopy
from pathlib import Path
from io import BytesIO
import json
import pytest
from docx import Document
from w250 import sensibilidade as sa
from w250.modelo.rigidez import estimar, FATORES
from w250.modelo.ancoragem import avaliar
from w250.dados import ler, correspondente
from w250.mapa_mef import entrada, obter
from w250.modelo.premissas import memoria

FUSTE=dict(bx=750.,by=900.,h=900.,fck=25.)


def test_rigidez_e_geometria():
    v=estimar(32,'D38')
    assert v['Ec_MPa']==24150 and v['k0']==pytest.approx(40.87732376176818)
    assert not v['limitada']
    for t in (44.5,50.,63.):
        w=estimar(t,'D38')
        assert w['limitada'] and w['A_k']==pytest.approx(151946.01836602553)
        assert w['k0']==pytest.approx(39.47533645336106)
    assert estimar(32,'D38',1100.)['k0']<v['k0']<estimar(32,'D38',900.,35.)['k0']
    assert estimar(32,'D32')==v
    assert estimar(63,'D44')['A_liq']==pytest.approx(214190.266447)
    assert estimar(32,'D44',900.,55.)['Ec_MPa']==pytest.approx(.9375*21500*6.75**(1/3))
    for h,fc in [(float('nan'),25.),(-1.,25.),(500.,19.),(900.,61.)]:
        with pytest.raises(ValueError):
            estimar(32,'D38',h,fc)


def test_todas_as_solucoes():
    assert set(sa.disponiveis())=={'T1_11_6','T1t32','Bt44_5','C1_Mista','C1_10_8','Mx15',
        'C400_10_6','C400_11_6','C400_44_11_6','C600_50_11_6'}
    for nome in sa.disponiveis():
        rigido=ler(nome)
        assert correspondente(entrada(rigido))==nome
        dados=sa.salvo(rigido,FUSTE)
        for bx,by in [(700,800),(750,900),(800,950)]:
            p=dict(FUSTE,bx=bx,by=by)
            n=sa.integrar(rigido,dados,p)
            e=n['estudo_apoio']
            assert e['automatico'] is False and n['resumo']['automatico'] is False
            assert n['resumo']['k_N_mm3']==e['plano']['k0']
            assert len(e['linhas'])==5 and e['linhas'][0]['k'] is None
            assert [x['fator'] for x in e['linhas'][1:]]==sorted(FATORES)
            assert all(x['erro_F_N']<.1 and x['erro_M_Nmm']<20. for x in e['linhas'][1:])
            assert e['linhas'][2]['Uanc']==pytest.approx(avaliar(n,**p)['painel']['U'])
            for key,res in e['envoltoria'].items():
                assert res['maximo']==max(x[key] for x in e['linhas'][1:])
                assert res['minimo']==min(x[key] for x in e['linhas'][1:])
            assert obter(n) is n['campos']
            assert 'k_N_mm3' not in rigido['resumo']
            assert json.dumps(n,allow_nan=False)


def test_inversoes_e_resultados():
    def simular(nome):
        r=ler(nome)
        return sa.integrar(r,sa.salvo(r,FUSTE),FUSTE)
    assert 'controle local dos filetes' in simular('C400_10_6')['estudo_apoio']['mudancas']
    x=simular('C400_11_6')
    assert x['resumo']['Utr']<1<x['estudo_apoio']['envoltoria']['Uloc']['maximo']
    assert simular('C400_44_11_6')['estudo_apoio']['envoltoria']['Uloc']['maximo']<1
    assert 'filetes por comprimento' in simular('C1_10_8')['estudo_apoio']['mudancas']
    assert simular('C1_Mista')['estudo_apoio']['envoltoria']['Umetal']['minimo']>1
    n=simular('Bt44_5')
    v=avaliar(n,**FUSTE)
    z=v['painel']
    assert z['transicao']['incertas']==[4] and z['transicao']['muda']
    assert z['transicao']['U_ref']==pytest.approx(.920806619)
    assert z['U']==pytest.approx(1.067490574)
    assert z['grupo']['hastes']==[1,2,3] and z['critico']['hastes']==[1,4]
    assert z['U_sem_subconjuntos_cone']>1
    texto=memoria(n,v,None)
    assert all(j in texto for j in ['39,475','0,921','1,067','0,000150','0,006114'])


def test_impedir_uso_de_campos_incompativeis():
    r=ler('T1_11_6')
    dados=sa.salvo(r,FUSTE)
    for p in [dict(FUSTE,h=901.),dict(FUSTE,fck=30.)]:
        assert sa.salvo(r,p) is None
        with pytest.raises(ValueError):sa.integrar(r,dados,p)
    for criar_erro in [lambda d:d['solucoes'].pop(),lambda d:d['solucoes'].reverse(),
                       lambda d:d['solucoes'][0]['campos']['dz_mm'].__setitem__(0,-99.),
                       lambda d:d['solucoes'][1]['campos']['p_MPa'].__setitem__(0,99.),
                       lambda d:d['solucoes'][2]['hastes'][0].update(T_kN=100.)]:
        editado=deepcopy(dados)
        criar_erro(editado)
        with pytest.raises(ValueError):sa.integrar(r,editado,FUSTE)
    with pytest.raises(ValueError):sa.integrar(ler('C1_10_8'),dados,FUSTE)


def test_fluxo_apoio_e_exportacoes(monkeypatch):
    from streamlit.testing.v1 import AppTest
    from streamlit.delta_generator import DeltaGenerator
    saidas={}
    original=DeltaGenerator.download_button
    def capturar(self,label,data,file_name=None,*args,**kwargs):
        if file_name and file_name.startswith('W250_'):
            saidas[file_name]=data
        return original(self,label,data,file_name,*args,**kwargs)
    monkeypatch.setattr(DeltaGenerator,'download_button',capturar)
    a=AppTest.from_file(str(Path(__file__).resolve().parents[1]/'app.py'),default_timeout=120).run()
    a.button(key='nav_guide_card_base_w_biaxial').click().run()
    assert all(r.key != "bb_metodo" for r in a.radio)
    a.radio(key="w250_origem").set_value("Campanha calculada").run()
    assert not a.exception and not a.checkbox(key='w250_referencia').value
    a.selectbox(key='w250_cenario').select('Estudo • 750 × 900 mm')
    a.selectbox(key='w250_caso').select('Bt44_5').run()
    assert not a.exception and a.metric[-1].value=='1,136'
    assert any('tração próxima de zero' in m.value for m in a.warning)
    prefixo='W250_R31_Bt44_5'
    for modo in ('Resumida','Completa'):
        d=Document(BytesIO(saidas[prefixo+'_'+modo+'.docx']))
        texto=' '.join(p.text for p in d.paragraphs)
        assert all(s in texto for s in ('39,475','0,989','1,136','0,000152','Sem aprovação automática'))
        assert len(d.inline_shapes)>=(4 if modo=='Resumida' else 6)
    def dados():return json.loads(saidas[prefixo+'.json'])
    assert dados()['ancoragem']['painel']['transicao']['muda']
    assert dados()['r29']['acoplado'] and dados()['resumo']['Vmax']==pytest.approx(10.)
    a.checkbox(key='w250_arruela_soldada').check().run()
    assert not a.exception and dados()['r29']['soldada'] and dados()['r29']['perna']==6.
    assert dados()['resumo']['Vmax']==pytest.approx(5.)
    assert dados()['ancoragem']['painel']['U']==pytest.approx(1.0855383)
    assert dados()['estudo_apoio']['envoltoria']['Uel']['maximo']<1
    assert dados()['r29']['arruelas'][0]['Usolda']<1
    a.number_input(key='w250_arruela_perna').set_value(4.).run()
    assert not a.exception and dados()['r29']['arruelas'][0]['Usolda']>1
    assert dados()['r29']['Uarruela']>1
    a.checkbox(key='w250_arruela_soldada').uncheck().run()
    assert not a.exception and not dados()['r29']['soldada'] and dados()['r29']['perna'] is None
    assert dados()['estudo_apoio']['envoltoria']['Uel']['maximo']>1
    a.selectbox(key='w250_cenario').select('Estudo • 800 × 950 mm').run()
    assert not a.exception and dados()['ancoragem']['painel']['U']<1
    assert not dados()['ancoragem']['painel']['transicao']['muda']
    a.number_input(key='w250_fck').set_value(35.).run()
    assert not a.exception and 'estudo_apoio' not in dados()
    assert any('Apenas o apoio rígido' in m.value for m in a.warning)
    a.number_input(key='w250_fck').set_value(25.).run()
    assert not a.exception and 'estudo_apoio' in dados()
    a.selectbox(key='w250_caso').select('C400_11_6').run()
    assert not a.exception and any('controle local dos filetes' in m.value for m in a.warning)
    a.button(key='w250_editar').click().run()
    next(b for b in a.button if b.label=='Resolver pelo MEF').click().run()
    assert not a.exception and a.session_state['w250_calculado'][1]['resumo']['id']=='C400_11_6'
    assert 'estudo_apoio' in json.loads(saidas['W250_R31_C400_11_6.json'])
