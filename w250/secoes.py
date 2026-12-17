"""Seções do pilar na base 3D. Todas as dimensões do MEF estão em mm."""
from functools import lru_cache
import re
from .modelo.geometria import REFERENCIA, perfil, geometria

PADRAO = "W 250 x 44,8"
MANUAL = "I/H · informar dimensões"
AVISO = ("Seção fora da campanha do W 250 × 44,8. Os resultados desta geometria são de estudo "
         "e requerem verificação independente antes do uso em projeto.")


def do_catalogo(p):
    """O catálogo informa o trecho reto da alma arredondado a milímetros."""
    if p.family in ("W", "HP"):
        raio = round((p.d - 2*p.tf - p.clear)/2)
    elif p.family in ("VS", "CS", "CVS"):
        raio = 0
    else:
        raise ValueError("O MEF exige uma seção I/H de mesas iguais e alma centrada.")
    return perfil(dict(nome=p.name.rstrip("*").replace(" x ", " × "), d=p.d, bf=p.bf,
                       tw=p.tw, tf=p.tf, r=raio))


@lru_cache(maxsize=1)
def catalogo():
    from lro.models import profiles
    return {k: do_catalogo(p) for k, p in profiles().items()
            if p.family in ("W", "HP", "VS", "CS", "CVS")}


def prefixo(p):
    if p is None:
        return "W250_R31_"
    return "Base_" + re.sub(r"[^0-9A-Za-z]+", "_", p["nome"]).strip("_") + "_3D_"


def referencia():
    """A cópia editável de um caso gravado começa com o perfil gravado."""
    import streamlit as st
    for k in ("w250_perfil", "ultimo_w250_perfil"):
        st.session_state[k] = PADRAO


def editar(dados):
    """Permite editar uma nova bitola mesmo que já exista uma seção manual."""
    import streamlit as st
    st.session_state["w250_secao_manual"] = dados.copy()
    st.session_state["w250_perfil"] = MANUAL
    st.session_state["ultimo_w250_perfil"] = MANUAL
    for k in ("d", "bf", "tw", "tf", "r"):
        st.session_state["w250_manual_"+k] = dados[k]


def selecionar():
    import streamlit as st
    from .vistas import fmt
    opcoes = catalogo()
    itens = [MANUAL, *opcoes]
    estado = st.session_state
    salvo = estado.get("ultimo_w250_perfil", PADRAO)
    escolha = st.selectbox("Seção do pilar", itens, key="w250_perfil",
        index=itens.index(salvo if salvo in itens else PADRAO),
        help="Pesquise pela bitola ou escolha I/H para editar as dimensões. "
             "A alma deve estar centrada entre mesas iguais e paralelas.")
    estado["ultimo_w250_perfil"] = escolha
    if escolha == MANUAL:
        valores = estado.get("w250_secao_manual", estado.get("w250_secao_base", REFERENCIA))
        medidas = {}
        for col, chave, label in zip(st.columns(5), ("d", "bf", "tw", "tf", "r"),
                                    ("Altura d", "Largura bf", "Esp. alma tw", "Esp. mesa tf", "Raio r")):
            medidas[chave] = col.number_input(f"{label} (mm)", min_value=0., value=float(valores[chave]),
                                              step=0.1, format="%.2f", key="w250_manual_"+chave)
        estado["w250_secao_manual"] = medidas
        nome = "I/H " + " × ".join(fmt(medidas[k]) for k in ("d", "bf", "tw", "tf")) + " · r " + fmt(medidas["r"])
        dados = dict(medidas, nome=nome)
        st.caption("Use a altura total e a largura total de uma mesa. Para seção soldada sem raio, informe r = 0.")
    else:
        dados = opcoes[escolha]
        estado["w250_secao_base"] = dados
        st.caption(f"Altura **{fmt(dados['d'])} mm**  ·  Mesas **{fmt(dados['bf'])} × {fmt(dados['tf'])} mm**  ·  "
                   f"Alma **{fmt(dados['tw'])} mm**  ·  Raio **{fmt(dados['r'])} mm**")
        if dados["r"]:
            st.caption("Raio estimado pelo trecho reto da alma do catálogo. Confira com o fabricante.")
        st.button("Editar dimensões desta seção", key="w250_copiar_secao", on_click=editar, args=(dados,))
    try:
        g = geometria(dados)
    except ValueError as exc:
        st.warning(str(exc))
        st.stop()
    if not g.r:
        st.caption("A união longitudinal alma–mesas é considerada contínua. Confira as soldas de fabricação separadamente.")
    # Apenas a bitola exata do acervo pode herdar as soluções históricas.
    if escolha == PADRAO and dados == REFERENCIA:
        return None
    st.warning(AVISO)
    return dados
