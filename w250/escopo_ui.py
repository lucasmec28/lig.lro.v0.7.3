"""Decisão por combinação e evidência de projeto. A troca de entrada limpa a declaração."""
from hashlib import sha256
import json
import streamlit as st
from .modelo import escopo31, leitura31
from .modelo.ancoragem import dados_fuste
from .modelo.premissas import indice_solda


def preparar(obj, anc, projeto):
    opcoes = {}
    if anc["r30"]["condicao"] == "montagem":
        chave = json.dumps([projeto, obj["resumo"]["id"], anc["r30"]["identificacao"], dados_fuste(anc)],
                           sort_keys=True, allow_nan=False)
        token = sha256(chave.encode()).hexdigest()[:20]
        with st.expander("Montagem das quatro arruelas • registro do projetista"):
            st.caption("Opcional para o estudo. O registro documenta a hipótese V/4 desta combinação. "
                       "A declaração não reduz nenhum índice nem comprova a execução em obra.")
            doc = st.text_input("Desenho ou especificação e revisão", key="w250_doc_"+token, max_chars=70)
            ok = st.checkbox("Conferi no detalhe a centragem das quatro arruelas, as tolerâncias, a mobilização "
                             "conjunta e a solda perimetral em obra após ajuste.", key="w250_conf_"+token)
            if ok and not doc.strip():
                st.warning("Identifique o desenho ou a especificação para registrar a declaração.")
            opcoes = dict(montagem=ok, documento=doc)
    return dict(obj, r31=escopo31.avaliar(obj, anc, **opcoes))


def mostrar(e):
    (st.error if e["excessos"] else st.warning if e["pendencias"] else st.info)(leitura31.resumo(e))
    if not e["rigido"]:
        maximos=e["maximos"]
        componentes=(("VM","Chapa"), ("Uq","Filete por comprimento"), ("Uloc","Garganta"),
                     ("UPT","Penetração"), ("Uel","Haste"), ("Uarruela","Arruela"),
                     ("Uanc","Ancoragem"), ("Umetal","Metal-base"), ("Upico","Pressão de pico"))
        valores=[f"{nome} **{indice_solda(maximos[chave])}**"
                 for chave,nome in componentes if maximos.get(chave) is not None]
        st.markdown("**Máximos por componente**  ·  "+"  ·  ".join(valores))
        st.caption("Envoltória das quatro rigidezes e hipóteses de corte. Os máximos podem ocorrer em situações diferentes. "
                   "Os valores em k₀ abaixo descrevem apenas o apoio nominal.")
    if e["pendencias"]:
        st.write(e["pendencias"][0])
    with st.expander("Pressão local, grupos de tração e limites da verificação"):
        for t in leitura31.textos(e):
            st.write(t)
        for t in e["pendencias"][1:]:
            st.warning(t)
        for titulo, colunas, linhas in leitura31.tabelas(e):
            st.caption(titulo)
            st.dataframe([dict(zip(colunas,l)) for l in linhas], hide_index=True, width="stretch")
        regioes = [{"k/k₀": p["fator"], "Região": r["id"], "C (kN)": r["C_kN"],
                    "Área (mm²)": r["area_mm2"], "Média (MPa)": r["media_MPa"],
                    "Pico (MPa)": r["pico_MPa"], "U pico": r["Upico"]}
                   for p in e["pressao"] for r in p["regioes"]]
        if regioes:
            st.caption("Regiões de contato. A numeração é própria de cada rigidez.")
            st.dataframe(regioes,hide_index=True,width="stretch")
