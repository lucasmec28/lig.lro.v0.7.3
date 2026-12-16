"""O resultado local e a conferência numérica não constituem liberação global."""
import csv
import json
import pytest
from w250.dados import acervo29, ler
from w250.modelo import conferencia31, escopo31, leitura31
from w250.modelo.ancoragem import avaliar
from w250.modelo.detalhe29 import aplicar
from w250.modelo.soldas import incorporar
from w250.modelo.premissas import memoria, versao
from w250.sensibilidade import integrar, salvo, disponiveis


def serie(nome, modo="solta", bx=800., by=950., *, perna=6., rigido=False, fck=25., graute=50.):
    base = acervo29(modo) if nome=="Bt44_5" else ler(nome)
    p = dict(bx=bx,by=by,h=900.,fck=fck,graute=graute)
    d = dict(soldada=modo=="soldada",perna=perna if modo=="soldada" else None)
    obj = (aplicar(incorporar(base),fck=fck,**d) if rigido else
           integrar(base,salvo(base,p),p,d))
    return obj, avaliar(obj, **p)


def test_matriz_e_limite_de_uso():
    with conferencia31.BASE.open(encoding="utf-8-sig") as arq:
        esperado = list(csv.DictReader(arq, delimiter=";"))
    assert len(esperado) == len({row["chave"] for row in esperado}) == 60
    assert set(row["caso"] for row in esperado) == set(disponiveis())
    livres = []
    for linha in esperado:
        o, a = serie(linha["caso"],linha["arruela"],float(linha["bx"]),float(linha["by"]))
        e = escopo31.avaliar(o,a)
        assert e["chave"]==linha["chave"] and e["cobertura"]=="reproduzida"
        assert e["excessos"]==linha["excessos"].split() and e["escopo"]==linha["escopo"]
        assert not e["automatico"] and not e["validacao_integral"]
        assert e["maximos"]["Uanc"] == e["grupos"]["U_final"]
        assert e["maximos"]["Uel"] == a["r30"]["envoltoria"]["Uel"]["maximo"]
        assert len(e["pressao"])==4 and len(e["grupos"]["linhas"])==4
        json.dumps(e, allow_nan=False)
        if not e["excessos"] and not e["pendencias"]:
            livres.append(linha["caso"])
    assert len(livres)==18 and set(livres)=={"C400_44_11_6","T1_11_6","Mx15"}


def test_montagem_documentada_nao_elimina_excesso():
    v, a = serie("Bt44_5","soldada",750,900)
    ref=escopo31.avaliar(v,a)
    vazio=escopo31.avaliar(v,a,montagem=True,documento="   ")
    e=escopo31.avaliar(v,a,montagem=True,documento=" Desenho  1 ")
    assert ref==vazio and not ref["declarada"] and e["declarada"]
    assert e["excessos"]==ref["excessos"] and e["maximos"]==ref["maximos"]
    assert e["transferencia"]=="rever" and "Uel" in e["excessos"]
    assert e["grupos"]["muda_transicao"] and e["maximos"]["Uel"]==pytest.approx(1.0618457748)
    assert e["documento"]=="Desenho 1" and e["escopo"]=="rever"
    obj=dict(v,r31=e)
    tx=memoria(obj,a)
    assert versao(obj)=="R31" and leitura31.resumo(e) in tx and "Desenho 1" in tx
    assert "U trans." in tx and "trações quase nulas" in tx
    with pytest.raises(ValueError):
        escopo31.avaliar(v,a,montagem="não",documento="Exemplo")


def test_solto_perto_do_limite_independe_da_declaracao():
    e=escopo31.avaliar(*serie("Bt44_5"),montagem=True,documento="X")
    assert e["escopo"]=="triagem" and not e["documento"] and not e["declarada"]
    assert e["grupos"]["muda_subconjunto"] and e["grupos"]["muda_rigidez"]
    assert "Uanc" in e["excessos"] and "1,002" in " ".join(leitura31.textos(e))


@pytest.mark.parametrize("caso,tipo", [("B170","referencia"), ("T1_PT","experimental"), ("T1_Mista","experimental")])
def test_apoio_rigido_ou_penetracao(caso,tipo):
    e=escopo31.avaliar(*serie(caso,rigido=True))
    assert e["escopo"]==tipo and e["rigido"] and e["maximos"]["Upico"] is None
    assert len(e["pressao"])==1 and e["pressao"][0]["estado"]=="rigido"
    assert "Sem pico local" in " ".join(leitura31.textos(e))


def test_fora_do_dominio_ou_fora_da_campanha():
    assert escopo31.avaliar(*serie("Mx15",rigido=True,fck=55.,graute=110.))["escopo"]=="fora"
    e=escopo31.avaliar(*serie("Mx15",bx=801))
    assert e["cobertura"]=="externa" and e["escopo"]=="sem_corte"
    e=escopo31.avaliar(*serie("Mx15",graute=48))
    assert any("Graute" in s for s in e["pendencias"])
    assert e["cobertura"]=="externa"


def test_rejeitar_apoio_alterado_e_fuste_antigo():
    v,a = serie("Mx15")
    e=escopo31.avaliar(v,a)
    assert conferencia31.comparar(e["chave"],dict(e["maximos"],Uel=1.01))=="diverge"
    outro,b=serie("Mx15",bx=801.)
    with pytest.raises(ValueError, match="R31"):
        memoria(dict(outro,r31=e),b)
    v["estudo_apoio"]["controles31"][0]["pressao"]["Upico"]*=.9
    with pytest.raises(ValueError,match="pressão"):
        escopo31.avaliar(v,a)
    v["estudo_apoio"]["controles31"].pop()
    with pytest.raises(ValueError,match="quatro"):
        escopo31.avaliar(v,a)
