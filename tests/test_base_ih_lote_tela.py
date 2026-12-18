"""Interface do lote com duas soluções de referência do próprio aplicativo."""
from pathlib import Path
import json

import pytest
from streamlit.delta_generator import DeltaGenerator
from streamlit.testing.v1 import AppTest

from w250 import dados, importar
from w250.modelo.campos import entrada

ROOT = Path(__file__).resolve().parents[1]


def test_adicionar_apagar_reabrir_e_verificar(monkeypatch):
    arquivos = {}
    baixar = DeltaGenerator.download_button

    def obter(self, label, data, *args, **kwargs):
        if label == "Salvar projeto da base":
            arquivos["projeto"] = data.encode()
        return baixar(self, label, data, *args, **kwargs)

    monkeypatch.setattr(DeltaGenerator, "download_button", obter)
    tela = AppTest.from_file(str(ROOT / "app.py"), default_timeout=90).run()
    tela.button(key="nav_guide_card_base_w_biaxial").click().run()
    import w250.interface as ui
    chamadas = []

    def resolver(args, forcar=False):
        chamadas.append(args["acoes"][0])
        return dados.ler(dados.correspondente(args))

    monkeypatch.setattr(ui, "mef", resolver)
    tela.number_input(key="w250_LivreN").set_value(400.)
    tela.selectbox(key="w250_tp").select(32)
    tela.button(key="w250_adicionar").click().run()
    assert not tela.exception
    assert tela.button(key="w250_resolver_lote").disabled
    tela.number_input(key="w250_linha_2_N").set_value(-160.)
    tela.text_input(key="w250_linha_2_nome").set_value("C1").run()
    assert any("nome diferente" in msg.value for msg in tela.warning)
    tela.text_input(key="w250_linha_2_nome").set_value("C2").run()
    tela.button(key="w250_adicionar").click().run()
    tela.number_input(key="w250_linha_3_Mx").set_value(13.).run()
    tela.button(key="w250_linha_3_remover").click().run()
    assert not tela.error and not tela.exception
    projeto = arquivos["projeto"]
    assert importar.decodificar(projeto)["origem"]["lote"]["linhas"] == [["C2",-160.,0.,0.,0.,0.]]
    tela.radio(key="w250_presets").set_value("Mx").run()
    tela.radio(key="w250_presets").set_value("Livre").run()
    assert tela.number_input(key="w250_linha_2_N").value == -160.
    tela.file_uploader(key="w250_arquivo_json").set_value(("base.json", projeto, "application/json")).run()
    assert tela.number_input(key="w250_linha_2_N").value == -160.
    tela.button(key="w250_resolver_lote").click().run()
    assert not tela.exception and any("Uloc" in x.value for x in tela.error)
    r = tela.session_state["w250_cache_lote"]["resultado"]
    assert r["completo"] and chamadas == [400., -160.]
    indices = {a["chave"]:a["caso"] for a in r["envoltoria"]}
    assert indices["Uq"]=="C1" and indices["VM"]=="C2"
    tela.selectbox(key="w250_caso_detalhado").select("C2").run()
    assert not tela.exception
    tela.button(key="w250_resolver_lote").click().run()
    assert chamadas == [400., -160.]
    tela.number_input(key="w250_linha_2_N").set_value(-150.).run()
    assert not any(w.key=="w250_caso_detalhado" for w in tela.selectbox)


@pytest.mark.parametrize("linhas", [
    [["C1",2,0,0,0,0]], [["",1,0,0,0,0]], [["C2",1,2,3,0]],
    [["C2", True,2,3,4,5]], [["C2",1,2,3,4,5],["C2",1,2,3,4,5]],
])
def test_lote_malformado(linhas):
    obj=entrada(dados.ler("C400_10_6"))
    obj["origem"]=dict(lote=dict(principal="C1",linhas=linhas,selecao=[]))
    with pytest.raises(ValueError):
        importar.decodificar(json.dumps(obj))
