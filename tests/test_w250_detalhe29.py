"""Integração dos modos de corte, incluindo casos de capacidade esgotada."""
from copy import deepcopy
from math import hypot, pi, sqrt
import json
import pytest

from w250.dados import acervo29, ler
from w250.modelo.ancoragem import avaliar, armadura_dedicada
from w250.modelo.campos import assinatura, entrada
from w250.modelo.detalhe29 import aplicar, _haste
from w250.modelo.soldas import incorporar
from w250.sensibilidade import integrar, salvo

FUSTE = dict(bx=750., by=900., h=900., fck=25.)


@pytest.mark.parametrize("tipo,braco,pares,uel,ua", [
    ("solta", 101.3, [(6,-8),(0,-8),(6,0),(0,0)], 1.08208, 1.14514),
    ("soldada", 129.8, [(3,-4)]*4, .77432, 1.09600),
])
def test_reconstituir_as_cinco_solucoes(tipo,braco,pares,uel,ua):
    ori=acervo29(tipo)
    pacote=salvo(ori, FUSTE)
    antes=json.dumps([ori,pacote])
    detalhe=dict(soldada=tipo=="soldada",perna=6.)
    obj=integrar(ori,pacote,FUSTE,detalhe=detalhe)
    env=obj["estudo_apoio"]["envoltoria"]
    assert env["Uel"]["maximo"] == pytest.approx(uel,abs=1e-5)
    assert env["Uanc"]["maximo"] == pytest.approx(ua,abs=1e-5)
    for o in [ori,*pacote["solucoes"]]:
        assert entrada(o)["caminho"]==tipo
        r=o["resumo"]
        assert r["braco"]==pytest.approx(braco)
        assert r["controle_corte"]["reacao_vinculos_N"]<.0001
        h=o["hastes"]
        for i,(vx,vy) in enumerate(pares):
            assert [h[i]["Vx_kN"],h[i]["Vy_kN"]]==pytest.approx([vx,vy],abs=1e-10)
            # Reconstrução da tensão na raiz a partir do diâmetro resistente.
            d=sqrt(4*h[i]["raiz_mm2"]/pi)
            v=1000*hypot(vx,vy)
            sig=(1000*h[i]["T_kN"]+8*v*braco/d)/(pi*d*d/4)
            tau=16*v/(3*pi*d*d)
            assert h[i]["Uel"] == pytest.approx(sqrt(sig**2+3*tau**2)*1.10/379,abs=1e-7)
    anc=avaliar(obj,**FUSTE)
    assert anc["corte"]["detalhes"]["pryout_vetorial"]
    alt=armadura_dedicada(obj,anc,[400.]*4,420.,True)
    for c,m in zip(alt["cenarios"],sorted(obj["estudo_apoio"]["cenarios_armadura"],key=lambda a:a["fator"])):
        assert c["UV"] == avaliar(m["modelo"],**FUSTE)["painel"]["UV"]
    assert antes==json.dumps([ori,pacote])
    assert json.dumps(obj,allow_nan=False)


def test_resistencia_soldada_individual_e_soma():
    v=aplicar(incorporar(acervo29("soldada")),25.,True)
    a=1.45*(44.5+6.25)/38.1*517/379*1.10/1.35
    fv=.45*pi*38.1**2/4*517/1350
    tmax=max(h["T_kN"] for h in v["hastes"])
    for h in v["hastes"]:
        x=h["Vs_kN"]
        # Equação quadrática do aço antes do limite do concreto.
        assert ((1+a*a)*x+.533*a*tmax)**2+(.533*h["T_kN"])**2 == pytest.approx((1+a*a)*fv**2)
        assert h["Vc_kN"]==pytest.approx(5*38.1**2*.85*25/1.4/1000)
        assert h["VRd_kN"]==min(h["Vs_kN"],h["Vc_kN"],h["Vi_kN"])
        assert h["contato_em"]=="arruela" and h["FcRd_kN"]==pytest.approx(88.5)
    assert v["r29"]["Ugrupo"]==pytest.approx(20/sum(h["VRd_kN"] for h in v["hastes"]))
    assert v["r29"]["Utransf"]>=v["r29"]["Ugrupo"]
    h=_haste(dict(h,T_kN=500.), 3.,-4., v["resumo"],129.8,v["r29"]["arruelas"][0],True,500.,25.)
    assert h["VRd_kN"]==0 and h["UVrd"] is None and h["Utransf"]>1
    assert json.dumps(h,allow_nan=False)


def test_rejeitar_mistura_entre_detalhes():
    s, w=acervo29("solta"), acervo29("soldada")
    assert assinatura(s)!=assinatura(w)
    with pytest.raises(ValueError): aplicar(w,soldada=False)
    with pytest.raises(ValueError): integrar(s,salvo(w,FUSTE),FUSTE,detalhe=dict(soldada=False))
    adulterado=deepcopy(s)
    adulterado["hastes"][0]["Vx_kN"]+=1.
    with pytest.raises(ValueError): aplicar(adulterado)
    adulterado=deepcopy(s)
    adulterado["resumo"]["controle_corte"]["reacao_vinculos_N"]=3.
    with pytest.raises(ValueError): aplicar(adulterado)
    with pytest.raises(ValueError): aplicar(aplicar(s))
    with pytest.raises(ValueError): avaliar(aplicar(s),fck=35.)


@pytest.mark.parametrize("nome",["Mx15","My15","T1_11_6","C400_11_6"])
def test_sem_corte_externo(nome):
    a=aplicar(incorporar(ler(nome)))
    assert a["resumo"]["Vmax"]==0
    assert a["r29"]["Vsd_kN"]==0
    assert not any("fileira" in s for s in a["r29"]["avisos"])
    assert all(x["Usolda"]==0. for x in a["r29"]["arruelas"])
    assert avaliar(a)["painel"]["UV"]==0
    assert "caminho" not in entrada(a)
