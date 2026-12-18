"""Combinações na mesma ligação. Um conjunto de resultados por sessão e por detalhe."""
from hashlib import sha256
import gzip
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import streamlit as st

from . import importar, lote

CAMPOS = ("N", "Mx", "My", "Vx", "Vy")


def _acrescentar():
    estado = st.session_state
    i = estado.get("w250_seq_lote", 1) + 1
    estado["w250_seq_lote"] = i
    estado.setdefault("w250_ids_lote", []).append(i)


def _remover(i):
    st.session_state["w250_ids_lote"].remove(i)
    st.session_state.get("w250_guardar_lote", {}).pop(i, None)


def _linhas():
    estado = st.session_state
    origem = estado.get("w250_origem_json", {})
    salvas = origem.get("lote", {}).get("linhas", [])
    if "w250_ids_lote" not in estado:
        estado["w250_ids_lote"] = list(range(2, len(salvas)+2))
        estado["w250_seq_lote"] = len(salvas)+1
    linhas = []
    valores_salvos = estado.setdefault("w250_guardar_lote", {})
    for i in estado["w250_ids_lote"]:
        chave = f"w250_linha_{i}_"
        anterior = salvas[i-2] if i-2 < len(salvas) else [f"C{i}", *([0.]*5)]
        anterior = valores_salvos.get(i, anterior)
        colunas = st.columns([1.5, 1, 1, 1, 1, 1, .55], vertical_alignment="bottom")
        nome = colunas[0].text_input("Combinação", value=anterior[0], key=chave+"nome", max_chars=80)
        valores = [col.number_input(k+(" (kN·m)" if k.startswith("M") else " (kN)"),
                                     value=float(v), key=chave+k, format="%.6f")
                   for k, col, v in zip(CAMPOS, colunas[1:6], anterior[1:])]
        colunas[-1].button("×", key=chave+"remover", help="Excluir esta linha",
                          on_click=_remover, args=(i,))
        linhas.append([nome.strip(), *valores])
        valores_salvos[i] = linhas[-1]
    return linhas


def entradas(acoes, origem):
    """A primeira combinação continua nos cinco campos originais, inclusive no JSON."""
    if not st.session_state.get("w250_ids_lote") and "lote" not in origem:
        st.session_state.setdefault("w250_ids_lote", [])
    anterior = st.session_state.get("w250_guardar_lote_config", origem.get("lote", {}))
    primeira = origem.get("combinacao", anterior.get("principal", "C1"))
    linhas = []
    opcoes = origem.get("combinacoes", {})
    escolhidas = []
    if opcoes:
        escolhidas = st.multiselect("Outras combinações do arquivo para verificar junto",
                                    list(opcoes), default=anterior.get("selecao", []),
                                    key="w250_escolha_lote",
                                    help="A combinação ativa já está incluída. Selecione apenas os demais casos desejados.")
        escolhidas = [k for k in escolhidas if k != primeira]
    ha_linhas = bool(st.session_state.get("w250_ids_lote", anterior.get("linhas", [])))
    if (ha_linhas or escolhidas) and not opcoes:
        primeira = st.text_input("Nome da primeira combinação", primeira, key="w250_nome_inicial", max_chars=80).strip()
    if ha_linhas:
        linhas = _linhas()
    st.button("Adicionar combinação", key="w250_adicionar", on_click=_acrescentar, icon=":material/add:")
    doc = {k:v for k,v in origem.items() if k != "lote"}
    st.session_state["w250_guardar_lote_config"] = dict(principal=primeira, selecao=escolhidas)
    if not (linhas or escolhidas):
        return doc, None, None
    info = dict(principal=primeira, linhas=linhas, selecao=escolhidas)
    doc["lote"] = info
    try:
        importar.validar_lote(doc)
    except ValueError as exc:
        st.warning(str(exc))
        return doc, {}, str(exc)
    casos = {primeira: [*acoes, origem.get("Mz_kNm", 0.)]}
    casos.update({k:opcoes[k] for k in escolhidas})
    casos.update({nome:[*valores, 0.] for nome,*valores in linhas})
    vazios = [nome for nome, v in casos.items() if not any(v[:5])]
    st.caption(f"{len(casos)} combinações com o mesmo detalhe. O cálculo é sequencial e pode levar "
               "vários minutos por combinação. O lote inclui o apoio rígido e as quatro rigidezes do concreto.")
    erro = None
    if vazios:
        erro = "Informe esforços diferentes de zero em " + ", ".join(vazios[:5]) + "."
        st.caption(erro)
    return doc, casos, erro


def _id(valores):
    return sha256(json.dumps(valores, sort_keys=True, allow_nan=False).encode()).hexdigest()


def _cache(args, p, detalhe):
    fixos = {k:v for k,v in args.items() if k not in ("acoes", "caminho", "apoio_elastico")}
    codigo = _id([fixos,p,detalhe])
    memoria = st.session_state.get("w250_cache_lote")
    if not memoria or memoria["codigo"] != codigo:
        memoria = dict(codigo=codigo, pasta=TemporaryDirectory(prefix="lro_ih_"), resumos={})
        st.session_state["w250_cache_lote"] = memoria
    return memoria


def _rodar(args, p, detalhe, casos, resolver, cache):
    pasta = Path(cache["pasta"].name)
    barra = st.progress(0.)
    blocos = []
    for i,(nome, vetor) in enumerate(casos.items(), 1):
        barra.progress((i-1)/len(casos), text=f"Calculando {i} de {len(casos)} · {nome}")
        chave = _id([nome, vetor])
        arquivo = pasta / (chave + ".gz")
        salvo = cache["resumos"].get(chave)
        if salvo and arquivo.is_file():
            blocos.append(salvo)
            continue

        def guardar(rotulo, dados, rigido, pacote):
            with gzip.open(arquivo, "wt", encoding="utf-8", compresslevel=1) as f:
                json.dump([rigido, pacote], f, allow_nan=False, separators=(",",":"))

        bloco = lote.executar(args,p,detalhe,{nome:vetor},resolver,guardar=guardar)
        if bloco["completo"]:
            cache["resumos"][chave] = bloco
        blocos.append(bloco)
    barra.empty()
    return lote.combinar(blocos)


def _tabela(r):
    linhas = r["envoltoria"] if r["completo"] else r["parcial"]
    dados = []
    for x in linhas:
        nomes = x["empates"]
        caso = "Todas" if len(nomes) == r["resolvidos"] and len(nomes)>1 else " · ".join(nomes[:3])
        if len(nomes)>3 and caso != "Todas":
            caso += f" e mais {len(nomes)-3}"
        fator = x.get("fator")
        dados.append({"Critério": x["criterio"] + (" *" if x["informativo"] else ""),
                      "Aproveitamento máximo": 100*x["valor"], "Combinação":caso,
                      "k/k₀": float(fator) if fator is not None else None,
                      "Situação": "Referência" if x["informativo"] else ("Rever" if x["valor"]>1 else "≤ 100%")})
    if dados:
        st.dataframe(dados, hide_index=True, width="stretch", column_config={
            "Aproveitamento máximo":st.column_config.NumberColumn(format="%.3f %%")})
        st.caption("A decisão usa valores sem arredondamento. * Indica referência informativa. "
                   "Em caso de empate, k/k₀ corresponde à primeira ocorrência.")
        with st.expander("Aproveitamentos por combinação e empates"):
            matriz = [{"Combinação":nome, **{r["rotulos"][k]:v for k,v in item["indices"].items()}}
                      for nome,item in r["casos"].items()]
            st.caption("Nesta tabela, 1,0 equivale a 100%. Células vazias indicam critérios sem aplicação.")
            st.dataframe(matriz, hide_index=True, width="stretch")
            for x in linhas:
                if 1<len(x["empates"])<r["resolvidos"]:
                    st.text(x["criterio"] + " — " + " · ".join(x["empates"]))


def verificar(args, p, detalhe, casos, projeto, impedimento, resolver):
    """A chave da saída inclui todos os esforços e o detalhe, sem aproveitar dados obsoletos."""
    cache = _cache(args, p, detalhe)
    assinatura = _id(casos)
    if st.button(f"Verificar {len(casos)} combinações", type="primary", key="w250_resolver_lote",
                 disabled=bool(impedimento)) and not impedimento:
        cache.pop("resultado", None)
        st.session_state.pop("w250_calculado", None)
        st.session_state.pop("w250_apoio", None)
        cache["resultado"] = _rodar(args,p,detalhe,casos,resolver,cache)
        cache["assinatura"] = assinatura
    if impedimento or cache.get("assinatura") != assinatura or "resultado" not in cache:
        st.stop()
    r = cache["resultado"]
    st.subheader("Envoltória por critério" if r["completo"] else "Resultados parciais · envoltória incompleta")
    st.caption(f"{r['resolvidos']} de {r['total']} combinações resolvidas. "
               "As pendências construtivas e os limites do modelo continuam aplicáveis.")
    for msg in r["avisos"]:
        st.warning(msg)
    for nome, msg in r["falhas"].items():
        st.error(f"{nome} — {msg}")
    if r["falhas"]:
        st.caption("Verifique novamente para repetir apenas os casos pendentes se o detalhe for mantido.")
    if not r["casos"]:
        st.stop()
    _tabela(r)
    pendencias = list(dict.fromkeys(a for c in r["casos"].values() for a in c["pendencias"] if not a.startswith("Mz =")))
    if pendencias:
        with st.expander("Pendências e limites das combinações", expanded=True):
            for msg in pendencias:
                st.write(msg)
    from . import relatorio_lote
    st.download_button("Word da envoltória", relatorio_lote.word(r,args,p,detalhe,projeto),
                       "Base_IH_Envoltoria.docx",
                       "application/vnd.openxmlformats-officedocument.wordprocessingml.document", on_click="ignore")
    nome = st.selectbox("Combinação para ver mapas e memória individual", list(r["casos"]),
                        key="w250_caso_detalhado")
    arquivo = Path(cache["pasta"].name)/(_id([nome, casos[nome]])+".gz")
    try:
        with gzip.open(arquivo, "rt", encoding="utf-8") as f:
            rigido, pacote = json.load(f)
    except (OSError, ValueError, EOFError):
        cache["resumos"].pop(_id([nome, casos[nome]]),None)
        st.warning("Mapas indisponíveis na sessão. Verifique novamente para recuperá-los.")
        st.stop()
    return nome, rigido, pacote
