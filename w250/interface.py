"""Verificação local pelo MEF da placa sem enrijecedores, com decisão por combinação."""

from threading import Lock
from lro.base_medidas import a11, linhas, notas
from lro.base_w250_mc import word
from . import recursos31, desenho31, interferencias31, escopo_ui, painel, mapa_solda, sensibilidade as sa
from .modelo import arruela29
from .modelo.geometria import geometria
from . import secoes, importar, lote_ui
from .modelo.premissas import tabelas_apoio, leitura_apoio, hipoteses_rigidez
from .modelo.premissas import resumo_armadura, tabela_armadura, resumo_ancoragem_apoios
from .modelo.detalhe29 import aplicar
from .modelo import leitura30
from .modelo.leitura29 import tabelas as tabelas29, textos as textos29
from .dados import acervo29, casos_integral, ler, correspondente, adicionais, novos, novos_apoio, comparaveis
from .modelo.bitolas import BITOLAS
from .modelo.escopo31 import aviso_detalhe
from .modelo.soldas import incorporar, MODOS, malhas
from .modelo.premissas import detalhe_soldas
import streamlit as st
import os, json, subprocess, sys
from pathlib import Path
from .modelo.ancoragem import avaliar, armadura_dedicada, cenarios
from .modelo.premissas import excessos_fora_do_nominal, memoria, premissas, indice_solda, equacao_indice, texto_apoio

m = Path(__file__).resolve().parent / "modelo"


def f(x, n=3):
    return "—" if x is None else f"{x:.{n}f}".replace(".", ",")


@st.cache_resource(show_spinner=False)
def fila_w250():
    return Lock()


def mef(p, forcar=False):
    if not forcar and p.get("caminho") and "apoio_elastico" not in p:
        orig={k:v for k,v in p.items() if k!="caminho"}
        if correspondente(orig)=="Bt44_5":
            st.caption("O caso biaxial coincide com a combinação arquivada. Usado o MEF do detalhe selecionado.")
            return acervo29(p["caminho"])
    pronto = None if forcar or "apoio_elastico" in p else correspondente(p)
    if pronto:
        st.caption(
            "Combinação idêntica ao caso "
            + pronto
            + ". Foram reutilizados os resultados equilibrados da campanha."
        )
        return ler(pronto)
    lock = fila_w250()
    if not lock.acquire(blocking=False):
        raise ValueError(
            "O servidor já resolve outra combinação. Tente novamente quando ela terminar."
        )
    try:
        recursos31.conferir(p)
        try:
            x = subprocess.run(
                [sys.executable, str(m / "execucao.py")],
                cwd=m,
                input=json.dumps(p).encode(),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env={**os.environ, "PYTHONUTF8": "1", "OPENBLAS_NUM_THREADS": "1",
                     "OMP_NUM_THREADS": "1", "MKL_NUM_THREADS": "1"},
                timeout=900,
            )
        except subprocess.TimeoutExpired as exc:
            raise ValueError(
                "A análise excedeu 15 minutos. Nenhum índice foi liberado."
            ) from exc
        if x.returncode:
            raise ValueError(
                "O MEF não obteve uma solução verificada. "
                + x.stderr.decode("utf8", "replace").strip().split("\n")[-1][-240:]
            )
        return json.loads(x.stdout)
    finally:
        lock.release()


def _editar_caso(r):
    """Importa o detalhe mecânico. Preserva as escolhas de projeto e de fuste."""
    secoes.referencia()
    estado = st.session_state
    estado.pop("w250_origem_json", None)
    for k in list(estado):
        if k.startswith(("w250_linha_", "w250_ids_lote", "w250_seq_lote", "w250_cache_lote",
                         "w250_nome_inicial", "w250_escolha_lote", "w250_guardar_lote")):
            estado.pop(k, None)
    estado["w250_origem"] = "Nova combinação"
    estado["ultimo_w250_presets"] = "Livre"
    estado.pop("w250_calculado", None)
    dados = painel.mapa_mef.entrada({"resumo":r})
    estado.setdefault("w250_acoes_editadas", {})["Livre"] = dados["acoes"]
    i = dados["i"]
    chave = "terminacaoPT" if r["solda"] != "filetes" else ("terminacao6" if i == 13 else "terminacao10")
    opcoes = dict(tp=r["t"], solda=r["solda"], tipo=r["tipo"], hef=float(r["hef"]),
                  curta=bool(r["curta"]), escala=r["escala"])
    opcoes[chave] = i
    if r["d"]:
        opcoes["d"] = float(r["d"])
    if r["alma"]:
        opcoes["alma"] = float(r["alma"])
    for k, v in opcoes.items():
        estado["ultimo_w250_"+k] = v


def _comparar(obj, p, detalhe):
    r = obj["resumo"]
    ids = [nome for nome in comparaveis(r) if nome != r["id"]]
    if not ids:
        return
    with st.expander("Comparar soldas do acervo no apoio rígido"):
        st.caption("Mesma chapa, hastes, embutimento, modelo de rigidez e recuo. "
                   "Confira a malha de cada linha. A ancoragem usa o fuste atual. "
                   "A distribuição linear da PT permanece em revisão. As alternativas usam o mesmo detalhe "
                   "de arruela como triagem sobre os campos históricos, sem refazer o equilíbrio do acervo.")
        def linha(v, a):
            m, sol = v["resumo"], v["soldas"]
            def indice(x):
                return "—" if x is None else indice_solda(x)
            return {"Caso":m["id"], "Malha":m["malha"],
                    "Mesa (mm)":painel.fmt(m["d"]) if m["d"] else "PT",
                    "Alma (mm)":painel.fmt(m["alma"]) if m["alma"] else "PT",
                    "Uq":indice(sol["Uq"]), "Uloc":indice(sol["Uloc"]),
                    "UPT":indice(sol["UPT"]), "Pico PT":indice(sol["U_pico_pt"]),
                    "Metal-base local":indice(v["r29"]["Umetal"]),
                    "Arruela":indice(v["r29"]["Uarruela"]), "Transferência":indice(v["r29"]["Utransf"]),
                    "Chapa":indice(m["VM"]), "Haste":indice(m["Uel"]), "Ancoragem":indice(a["painel"]["U"])}
        obj = aplicar(obj, fck=p["fck"], **detalhe)
        linhas = [linha(obj, avaliar(obj, **p))]
        for nome in ids:
            try:
                v = aplicar(incorporar(ler(nome)), fck=p["fck"], **detalhe)
                linhas.append(linha(v, avaliar(v, **p)))
            except (ValueError, KeyError, ArithmeticError):
                st.warning(f"Sem comparação verificada para {nome}.")
        st.dataframe(linhas, hide_index=True, width="stretch")
        st.caption("A primeira linha usa o detalhe atual no apoio rígido. Os outros casos são triagens. Para comparar apoios deformáveis, abra a alternativa e confira a sua própria série.")


def _apoio(rigido,p,so_rigido,detalhe,resolver_agora=False):
    """Cada reutilização confere a identidade mecânica, k e o equilíbrio externo."""
    if so_rigido:
        st.warning("Apoio rígido de referência. Reative a comparação antes de avaliar o detalhe.")
        return aplicar(rigido, fck=p["fck"], **detalhe)
    entrada=sa.entrada_mef(rigido,p)
    chave=(rigido["resumo"]["id"],json.dumps(entrada,sort_keys=True))
    gravado=st.session_state.get("w250_apoio")
    pacote=gravado[1] if gravado and gravado[0]==chave else sa.salvo(rigido,p)
    if pacote is None:
        k0=sa.parametros(rigido,p)["k0"]
        if not resolver_agora:
            st.warning(f"Apenas o apoio rígido está disponível com estes dados. "
                       f"Recalcule para analisar k₀ = {f(k0)} N/mm³ e a sensibilidade do detalhe.")
            if not st.button("Calcular apoio deformável e sensibilidade",key="w250_resolver_apoio"):
                if st.session_state.get("w250_origem")=="Nova combinação":
                    st.stop()
                return aplicar(rigido, fck=p["fck"], **detalhe)
        with st.spinner("Resolvendo o contato deformável nas quatro rigidezes…"):
            pacote=mef(entrada,forcar=True)
    nominal=sa.integrar(rigido,pacote,p,detalhe=detalhe)
    st.session_state["w250_apoio"]=(chave,pacote)
    return nominal


def _mostrar_apoio(obj,anc):
    estudo=obj.get("estudo_apoio")
    if estudo:
        pl=estudo["plano"]
        st.markdown("#### Apoio de concreto e graute")
        st.write(f"**k₀ = {f(pl['k0'])} N/mm³**  ·  Recalque máximo {f(obj['apoio']['recalque_mm'],4)} mm  ·  "
                 f"Pico de pressão {f(obj['apoio']['pico_MPa'])} MPa")
        if aviso := excessos_fora_do_nominal(estudo):
            st.error(aviso)
        for a in estudo['alertas']:st.warning(a)
        if not estudo['alertas']:
            st.caption("Sem alertas de rigidez para a distribuição original. Confira também as hipóteses de corte.")
        with st.expander("Comparar esforços, contato e índices por rigidez",expanded=bool(estudo['alertas'])):
            for cab,corpo in tabelas_apoio(estudo):
                st.dataframe([dict(zip(cab,row)) for row in corpo],hide_index=True,width="stretch")
            for s in leitura_apoio(obj):st.caption(s)
            for s in hipoteses_rigidez(pl):st.caption(s)
        st.caption("Os valores detalhados, os mapas e as forças do restante da memória correspondem a k₀. "
                   "O apoio rígido é uma referência separada.")
    tr=anc['painel']['transicao']
    if tr['incertas']:
        ids=", ".join(map(str,tr['incertas']))
        st.info(f"Tração próxima de zero nas hastes indicadas ({ids}). Faixa numérica de ±{f(tr['tol_N'],6)} N. "
                f"Índice de ancoragem de referência {indice_solda(tr['U_ref'])} e envoltória {indice_solda(tr['U_max'])}. "
                "A triagem inclui e exclui cada haste nessa faixa para a projeção do cone. As forças e o corte são preservados.")
        with st.expander("Ver grupos de hastes na transição"):
            st.dataframe([{"Projeção":", ".join(map(str,c["ativas"])),
                           "Cone crítico":", ".join(map(str,c["critico"])),
                           "U do cone":indice_solda(c["U_cone"]),
                           "U da ancoragem":indice_solda(c["U"])} for c in tr["cenarios"]],
                         hide_index=True,width="stretch")


def _mostrar_corte(anc):
    d = anc["r30"]
    if d["condicao"] == "sem_corte":
        st.caption(leitura30.resumo(anc))
        return
    if d["condicao"] == "historico":
        st.warning(leitura30.resumo(anc))
        return
    mensagem = st.error if d["excessos"] else st.warning
    mensagem(leitura30.resumo(anc))
    if d["muda"]:
        st.caption("A repartição do corte muda o atendimento ao limite de 1. O mapa e os índices originais "
                   "preservam a solução do MEF. Veja a verificação por fileira nas hastes.")
    st.caption(leitura30.textos(anc, curta=True)[0])
    if d["condicao"] == "montagem":
        st.caption(leitura30.TOLERANCIA)


def _tabelar_corte(anc):
    d = anc["r30"]
    for titulo, cab, corpo in leitura30.tabelas(anc):
        st.markdown("#### " + titulo)
        st.dataframe([dict(zip(cab, linha)) for linha in corpo], hide_index=True, width="stretch")
    for texto in leitura30.textos(anc)[1:]:
        st.caption(texto)
    with st.expander("Conferir cada distribuição e as quatro hastes"):
        st.caption("Apoio, hipótese e haste pertencem ao mesmo cenário. As hipóteses são alternativas.")
        registros = []
        for c in d["cenarios"]:
            for h, ar in zip(c["hastes"], c["arruelas"]):
                registros.append({
                    "Apoio": leitura30.rotulo_apoio(d,c), "Caso": leitura30.nome(c),
                    "Haste": "H"+str(h["haste"]), "T (kN)": f(h["T_kN"],2), "Vx (kN)": f(h["Vx_kN"],2),
                    "Vy (kN)": f(h["Vy_kN"],2), "V (kN)": f(h["V_kN"],2), "Uel": indice_solda(h["Uel"]),
                    "Transf.": indice_solda(h["Utransf"]), "Arruela": indice_solda(ar["U"]),
                })
        st.dataframe(registros, hide_index=True, width="stretch")


def _carregar_json():
    estado = st.session_state
    arquivo = estado.get("w250_arquivo_json")
    if arquivo is None:
        estado.pop("w250_erro_json", None)
        return
    try:
        doc, completo = importar.para_painel(arquivo.getvalue())
    except ValueError as exc:
        estado["w250_erro_json"] = str(exc)
        return
    a, p, arr = doc["inputs"], doc["fuste"], doc["arruelas"]
    nome = secoes.PADRAO
    if "perfil" in a:
        nome = next((k for k, v in secoes.catalogo().items()
                     if k != secoes.PADRAO and v == a["perfil"]), secoes.MANUAL)

    # A validação é atômica. Um arquivo rejeitado deixa a combinação anterior intacta.
    # O acervo de mapas calculados independe das entradas de projeto.
    for k in list(estado):
        if k.startswith(("w250_", "ultimo_w250_")) and k not in ("w250_arquivo_json", "w250_mapas"):
            del estado[k]
    estado["w250_origem_json"] = doc.get("origem", {})
    estado["w250_json_completo"] = completo
    estado["w250_titulo"] = doc["projeto"]
    estado["w250_referencia"] = "apoio_elastico" not in a
    estado["w250_arruela_soldada"] = arr["soldada"]
    if arr["soldada"]:
        estado["ultimo_w250_arruela_perna"] = float(arr["perna"])
    estado["w250_acoes_editadas"] = {"Livre": a["acoes"]}
    estado["ultimo_w250_perfil"] = nome
    if nome == secoes.MANUAL:
        estado["w250_secao_manual"] = a["perfil"].copy()
    estado["w250_fustes"] = {"Base"+k: p[k] for k in ("bx", "by", "ex", "ey", "h")}
    estado["w250_fustes"].update(Basecentral=not (p["ex"] or p["ey"]),
                                  fck=p["fck"], fc_aci=p["fc_aci"], graute=p["graute"],
                                  igual=p["fc_aci"] == p["fck"], duplo=p["graute"] == 2*p["fck"])
    chave = "terminacaoPT" if a["solda"] != "filetes" else ("terminacao6" if a["i"] == 13 else "terminacao10")
    estado["ultimo_w250_"+chave] = a["i"]
    estado["ultimo_w250_tp"] = a["t"]
    estado["ultimo_w250_hef"] = float(a["hef"])
    for k in ("solda", "tipo", "curta", "escala", "d", "alma"):
        estado["ultimo_w250_"+k] = a[k]


def _abrir_json():
    st.sidebar.file_uploader("Abrir entradas ou projeto (JSON)", type=["json"], max_upload_size=1,
        key="w250_arquivo_json", on_change=_carregar_json,
        help="Abre uma cópia editável e substitui as entradas atuais. Limite de 256 KiB. "
             "Os resultados e as confirmações de montagem são descartados.")
    erro = st.session_state.get("w250_erro_json")
    if erro:
        st.sidebar.error("JSON não carregado. " + erro + " As entradas anteriores foram mantidas.")
    elif "w250_json_completo" in st.session_state:
        completo = st.session_state.pop("w250_json_completo")
        st.sidebar.success("Cópia carregada. Confira os dados e resolva pelo MEF.")
        if not completo:
            st.sidebar.warning("Arquivo do MEF. Confira os valores iniciais do fuste, materiais e arruelas. "
                               "Sem perfil no arquivo, a seção de referência é W 250 × 44,8.")


def _salvar_json(args, so_rigido, projeto, p, detalhe, origem):
    dados = args if so_rigido else dict(args, apoio_elastico=dict(h=p["h"], fck=p["fck"]))
    perfil = args.get("perfil")
    if "lote" in origem or st.sidebar.checkbox("Incluir projeto, fuste e arruelas no JSON", key="w250_salvar_projeto"):
        dados = importar.projeto(dados, projeto, p, detalhe, origem)
        titulo = "Salvar projeto da base"
        nome = secoes.prefixo(perfil) + "projeto.json"
    else:
        titulo = "Salvar entradas do MEF"
        nome = "entrada_W250.json" if perfil is None else secoes.prefixo(perfil)+"entrada.json"
    try:
        if dados.get("origem", {}).get("combinacoes") or "lote" in origem:
            texto = json.dumps(dados, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        else:
            texto = json.dumps(dados, indent=2, allow_nan=False)
        importar.decodificar(texto)
    except ValueError as exc:
        st.sidebar.warning("Não foi possível salvar o JSON. " + str(exc))
        return
    st.sidebar.download_button(titulo, texto, nome, "application/json", on_click="ignore")


def _perna(coluna, rotulo, chave, padrao):
    # Na penetração total, zero indica ausência do filete. Ao voltar a filetes
    # usa-se a última perna positiva ou o valor de partida.
    valor = float(st.session_state.get("ultimo_"+chave) or padrao)
    perna = coluna.number_input(rotulo, min_value=.1, value=valor, step=.5,
                               format="%.2f", key=chave,
                               help="Digite a perna em mm com até duas casas decimais. "
                                    "Confira os limites de fabricação e o espaço para a solda.")
    painel.guardar(chave)
    return perna


def _arruelas(tipo="D38"):
    soldada=st.checkbox("Arruelas superiores soldadas à placa",key="w250_arruela_soldada",
        help="Exige quatro arruelas especiais centradas e soldadas pelo perímetro. Não se solda a haste.")
    perna=None
    if soldada:
        inicial = st.session_state.get("ultimo_w250_arruela_perna", importar.perna_arruela_inicial(tipo))
        perna=st.number_input("Perna do filete das arruelas (mm)",1.,15.,inicial,.5,key="w250_arruela_perna")
        st.caption("Com corte, V/4 depende do ajuste e da centragem das quatro arruelas e da solda perimetral em obra. "
                   "A solda de cada arruela deve desenvolver a resistência integral da haste ao corte.")
    else:
        st.caption("Arruelas soltas. "
                   "Com corte, use apenas para triagem até comprovar a transferência e as tolerâncias de montagem.")
    detalhe29=dict(soldada=soldada, perna=perna)
    caminho="soldada" if soldada else "solta"
    return detalhe29, caminho


def _previa(r,p,detalhe,acoes):
    soldada=detalhe["soldada"]
    if soldada:
        a=arruela29.calcular(r,0.,0.,**detalhe)
        st.caption(f"Perna da arruela de {painel.fmt(a['perna_min_mm'])} a {painel.fmt(a['perna_max_mm'])} mm "
                   "para a geometria nominal. Confirmar a resistência no cálculo.")
    avisos=interferencias31.avisos(r,p,**detalhe)
    if soldada:
        avisos.extend(interferencias31.transicoes(r,p,acoes[3:]))
    for texto in avisos:
        st.warning(texto)
    png=desenho31.desenhar(r,p,**detalhe)
    st.image(png,width="stretch",caption="Planta e corte da geometria atual em mm. Amplie para conferir as cotas.")
    return png,avisos


def render():
    st.caption("Perfil I/H em ASTM A572 Gr. 50  ·  Chapa A36  ·  E70  ·  4 chumbadores F1554 Gr. 55  ·  R31")
    st.caption("Verificação local para ações estáticas, sem torção ou atrito. Transferência integral pelas soldas. "
               "Sem aprovação automática. Confira o resultado de cada combinação e as condições de montagem.")
    _abrir_json()
    p,projeto=painel.concreto()
    titulo_mc = projeto
    if p["fck"] > 50:
        st.warning("fck acima de 50 MPa. Apenas estudo fora da faixa da NBR 8800:2024 para o apoio.")
    st.caption(f"**Fuste**  {painel.fmt(p['bx'])} × {painel.fmt(p['by'])} × {painel.fmt(p['h'])} mm  ·  "
               f"fck {painel.fmt(p['fck'])} MPa  ·  f′c {painel.fmt(p['fc_aci'])} MPa  ·  Graute {painel.fmt(p['graute'])} MPa. "
               "Edite o fuste e os materiais no painel lateral.")
    ids = casos_integral() + list(adicionais()) + list(novos()) + list(novos_apoio())
    prontos=sa.disponiveis()
    ids=sorted(ids,key=lambda n:(n not in prontos,n!="T1_11_6"))
    with st.sidebar.expander("Casos calculados e apoio de referência"):
        op=st.radio("Origem dos esforços",["Nova combinação"]+(["Campanha calculada"] if ids else []),key="w250_origem")
        so_rigido=st.checkbox("Consultar apenas o apoio rígido de referência",key="w250_referencia",
                   help="Consulta parcial. Esta opção não verifica a sensibilidade do apoio.")
    if so_rigido:
        st.info("Consulta parcial com apoio rígido. Desmarque a opção no painel lateral para verificar as quatro rigidezes.")
    resolver_agora=False
    pacote_lote=None
    if op == "Campanha calculada":
        st.markdown("**Campanha de referência · W 250 × 44,8**")
        st.caption("A indicação de 4 rigidezes vale para fck de 25 MPa e altura de 900 mm. "
                   "Em outra altura ou resistência, recalcule o apoio. Alterar a planta do fuste atualiza a ancoragem.")
        lista=painel.casos_disponiveis(ids)
        campos_disponiveis=painel.mapa_mef.disponiveis()
        rotulos={k:painel.descrever(k,campos_disponiveis) for k in lista}
        if "Bt44_5" in rotulos:
            rotulos["Bt44_5"] += "   ·   2 opções de corte"
        n = st.selectbox("Caso calculado",lista,key="w250_caso",format_func=rotulos.get,
              index=painel.lembrar("w250_caso",lista),
              help="Pesquise pelo código, pela ação ou pela espessura da placa. H, I, J e M identificam as malhas.")
        painel.guardar("w250_caso","w250_com_mapa")
        detalhe29,caminho=_arruelas()
        obj=acervo29(caminho) if n=="Bt44_5" else ler(n)
        ri=obj["resumo"]
        png,avisos=_previa(ri,p,detalhe29,[ri[k] for k in ("N","Mx","My","Vx","Vy")])
    else:
        perfil = secoes.selecionar()
        secao = geometria(perfil)
        nome,acoes=painel.acoes_livres()
        origem, casos, erro_lote = {}, None, None
        if nome == "Livre":
            origem, casos, erro_lote = lote_ui.entradas(acoes, st.session_state.get("w250_origem_json", {}))
        else:
            st.caption("Selecione Livre no painel lateral para adicionar combinações.")
        rotulos = {"filetes":"Filetes nas mesas e na alma",
                   "mista":"Penetração total nas mesas e filetes na alma",
                   "total":"Penetração total nas mesas e na alma"}
        st.markdown("#### Placa, soldas e chumbadores")
        st.caption("Exemplo Mx15 do W 250 × 44,8  ·  Chapa de 44,5 mm, filetes de 10 e 6 mm, hastes de 1½″ e "
                   "embutimento de 400 mm. Ajuste às ações e ao detalhe do seu projeto.")
        modo = st.sidebar.expander("Soldagem do perfil • opções de estudo").radio(
                        "Solda do perfil à placa", MODOS, format_func=rotulos.get,
                        index=painel.lembrar("w250_solda",MODOS), key="w250_solda")
        if modo != "filetes":
            st.info("Penetração total (PT) em estudo. O modelo considera a continuidade das partes fundidas. "
                    "Confirme o acesso, a preparação e o comprimento efetivamente ligado.")
        c = st.columns(3)
        op_t=importar.ESPESSURAS
        t = c[0].selectbox(
            "Espessura da chapa (mm)", op_t,index=painel.lembrar("w250_tp",op_t,op_t.index(44.5)),
            format_func=painel.fmt,
            key="w250_tp",help="As espessuras disponíveis correspondem às malhas do estudo."
        )
        d = alma = 0
        if modo == "filetes":
            d = _perna(c[1], "Perna nas mesas (mm)", "w250_d", 10.)
        else:
            c[1].metric("Mesas • PT", f"{painel.fmt(secao.tf)} mm")
        if modo != "total":
            alma = _perna(c[2], "Perna na alma (mm)", "w250_alma", 6.)
        else:
            c[2].metric("Alma • PT", f"{painel.fmt(secao.tw)} mm")
        c = st.columns(2)
        tipos = list(BITOLAS)
        tipo = c[0].selectbox("Chumbadores", tipos, key="w250_tipo",
                              format_func=lambda k: f"{BITOLAS[k].nome} · Ø{painel.fmt(BITOLAS[k].db, 3)} mm",
                              index=painel.lembrar("w250_tipo",tipos,tipos.index("D38")))
        hef = c[1].number_input("Embutimento efetivo (mm)", 100.0, 635.0, st.session_state.get("ultimo_w250_hef",400.0), 10.0,key="w250_hef",help="Faixa numérica do estudo de 100 a 635 mm. Não é um intervalo normativo.")
        detalhe29,caminho=_arruelas(tipo)
        with st.sidebar.expander("Malha e hipóteses do modelo"):
            lista_malhas = malhas(modo,d)
            chave = "w250_terminacaoPT" if modo!="filetes" else ("w250_terminacao10" if d>=10 else "w250_terminacao6")
            i = st.selectbox(
                "Malha e recuo",
                lista_malhas,index=painel.lembrar(chave,lista_malhas),key=chave,
                format_func={
                    8: "H • 0,75 mm",
                    9: "I • 0,375 mm",
                    10: "J • recuo 5 mm",
                    13: "M • raio refinado",
                }.get,
            )
            escala = 1.
            if modo != "total":
                escala = st.selectbox("Rigidez dos filetes × G/a", (1.0, 0.5, 2.0),key="w250_escala",index=painel.lembrar("w250_escala",[1.,.5,2.]))
                painel.guardar("w250_escala")
            else:
                st.caption("A continuidade da PT dispensa o fator de rigidez dos filetes.")
            curta = st.checkbox("Limitar trecho axial no concreto a 180 mm",value=st.session_state.get("ultimo_w250_curta",False),key="w250_curta")
            st.caption(
                "O trecho axial altera a rigidez da haste. A profundidade física até a face superior da porca rege os cálculos de concreto. O contato do apoio é unilateral. A rigidez do concreto é estimada pela geometria e pelo fck."
            )
        painel.guardar("w250_tp","w250_solda","w250_tipo","w250_hef","w250_presets","w250_curta",chave)
        args = dict(acoes=acoes,t=t,d=d,tipo=tipo,i=i,hef=hef,escala=escala,curta=curta,alma=alma,solda=modo)
        if perfil is not None:
            args["perfil"]=perfil
        if any(acoes[3:]):
            args["caminho"]=caminho
        try:
            importar.validar_soldas(args)
        except ValueError as exc:
            st.warning(str(exc))
            st.stop()
        if aviso := aviso_detalhe(args):
            st.warning(aviso)
        ri,detalhe=painel.medidas_previas(tipo,t,d,hef,curta,p,alma=alma,solda=modo,recuo=5. if i==10 else 0.,perfil=perfil)
        png,avisos=_previa(ri,p,detalhe29,acoes)
        for aviso in importar.avisos(origem, acoes):
            st.warning(aviso)
            avisos.append(aviso)
        painel.quadro(linhas(detalhe),notas(detalhe),detalhe)
        impedimento=painel.validar(args,p,detalhe)
        if impedimento:
            (st.warning if any(acoes) else st.caption)(impedimento)
        if casos is not None:
            if so_rigido:
                st.warning("Desmarque a consulta exclusiva ao apoio rígido para verificar o lote.")
                erro_lote = "A envoltória requer as quatro rigidezes do concreto."
            st.sidebar.caption("O JSON do lote inclui todas as combinações, o projeto, o fuste e as arruelas.")
        _salvar_json(args, so_rigido, projeto, p, detalhe29, origem)
        titulo_mc = importar.titulo_mc(projeto, origem, acoes)
        if casos is not None:
            if erro_lote and not casos:
                st.stop()
            rotulo, obj, pacote_lote = lote_ui.verificar(
                args, p, detalhe29, casos, projeto, impedimento or erro_lote, mef)
            editada = rotulo == origem.get("combinacao") and importar.alterada(origem, acoes)
            titulo_mc = " · ".join(filter(None, [projeto, rotulo])) + (" (ações editadas)" if editada else "")
            avisos = interferencias31.avisos(ri,p,**detalhe29)
            if detalhe29["soldada"]:
                avisos.extend(interferencias31.transicoes(ri,p,casos[rotulo][3:5]))
            avisos.extend(importar.avisos(dict(detalhe_preliminar=origem.get("detalhe_preliminar", False),
                                               Mz_kNm=casos[rotulo][5]), casos[rotulo][:5]))
            st.text("Resultado individual · " + titulo_mc)
        else:
            st.caption(
                "A resolução de uma nova combinação pode levar alguns minutos. O fck e a altura do fuste afetam a rigidez. Após editá-los, recalcule o apoio."
            )
            if st.button("Resolver pelo MEF", type="primary",disabled=bool(impedimento)) and not impedimento:
                resolver_agora=True
                st.session_state.pop("w250_calculado", None)
                try:
                    with st.spinner("Calculando a distribuição das forças e os contatos…"):
                        st.session_state.w250_calculado = (args, mef(args))
                except ValueError as e:
                    st.error(str(e))
            if impedimento or "w250_calculado" not in st.session_state:
                st.stop()
            ant, obj = st.session_state.w250_calculado
            if ant != args:
                st.info("Entradas modificadas. Recalcule a combinação.")
                st.stop()
        n = obj["resumo"]["id"]
        if n=="Livre":
            n="Nova_"+nome
            obj=dict(obj,resumo=dict(obj["resumo"],id=n))
    soldada=detalhe29["soldada"]
    try:
        referencia=incorporar(obj)
        avaliar(referencia,**p)
        if pacote_lote is not None:
            obj=sa.integrar(referencia,pacote_lote,p,detalhe=detalhe29)
        else:
            obj=_apoio(referencia,p,so_rigido,detalhe29,resolver_agora)
        sol = obj["soldas"]
        pt = obj.get("penetracao")
    except (ValueError, ArithmeticError, KeyError) as exc:
        st.error(f"Sem solução verificada para estes dados. {exc}")
        st.stop()
    r = obj["resumo"]
    if op == "Campanha calculada":
        st.button("Editar uma cópia deste caso", key="w250_editar", on_click=_editar_caso,
                  args=(r,), help="Leva as ações e medidas para a opção Livre e substitui os valores anteriores dessa opção.")
    secao = geometria(r.get("perfil"),r["tipo"])
    dim = f"{painel.fmt(secao.B)} × {painel.fmt(secao.L)}"
    prefixo = secoes.prefixo(r.get("perfil"))
    st.subheader(
        f"{secao.nome}    /    {n}    /    chapa {dim} × {painel.fmt(r['t'])} mm    /    {detalhe_soldas(r)}"
    )
    st.write(
        "    ·    ".join(
            k + " = " + f(r[k], 3) + (" kN·m" if k.startswith("M") else " kN")
            for k in ["N", "Mx", "My", "Vx", "Vy"]
        )
    )
    rigidez = f"rigidez {r['escala']:g} G/a  •  recuo {painel.fmt(r['recuo'])} mm" if obj["cordoes"] else "continuidade nas regiões fundidas"
    st.caption(
        f"Malha {r['malha']}  •  {rigidez}  •  haste Ø{f(r['diametro'], 3)} mm  •  furo Ø{r['furo']:g} mm  •  arruela {r['arruela']:g} × {r['arruela']:g} × {painel.fmt(r['ta'])} mm  •  graute {r['graute']:g} mm  •  hef {r['hef']:g} mm  •  Le {painel.fmt(r['Le'])} mm"
    )
    try:
        anc = avaliar(obj, **p)
        obj = escopo_ui.preparar(obj, anc, titulo_mc)
    except ValueError as e:
        st.error(str(e))
        st.stop()
    obj=dict(painel.campo_campanha(obj,mef),interferencias=avisos)
    escopo_ui.mostrar(obj["r31"])
    _mostrar_corte(anc)
    _mostrar_apoio(obj,anc)
    z = anc["painel"]
    g = z["grupo"]
    crit = z["critico"]
    b = z["borda"]
    alt = None
    for col, (txt, val) in zip(
        st.columns(5),
        [
            ("Solda • Uq elástico", r["Uq"]) if obj["cordoes"] else ("PT • seção", sol["UPT"]),
            ("Haste • Uel em k₀" if obj.get("estudo_apoio") else "Haste • Uel rígido", r["Uel"]),
            ("Chapa • VM", r["VM"]),
            ("Cone • grupo", g["U"] if g else None),
            ("Ancoragem • grupos em k₀" if obj.get("estudo_apoio") else "Ancoragem • grupos", z["U"]),
        ],
    ):
        col.metric(txt, "—" if val is None else indice_solda(val))
    if obj.get("estudo_apoio"):
        env = obj["estudo_apoio"]["envoltoria"]["Uanc"]
        (st.error if env["maximo"] > 1 else st.caption)(resumo_ancoragem_apoios(obj["estudo_apoio"]))
    if obj["cordoes"]:
        st.caption(f"Filetes • Uq {indice_solda(sol['Uq'])} em {r['cordao']}  ·  "
                   f"Uloc {indice_solda(sol['Uloc'])} em {sol['cordao_local']}, s = {f(sol['s_local_mm'],2)} mm")
    if pt:
        st.caption(f"PT • UPT de referência {indice_solda(pt['Umax'])} em {pt['critico']}  ·  "
                   f"Pico local sensível à malha {indice_solda(pt['U_pico_pt'])} em {pt['critico_pico_pt']}")
    alerta = st.error if sol.get("rever_envoltoria") or sol["grupos_rever"] or (pt and pt["Umax"]>1) else (st.warning if pt else st.info)
    alerta(("Em k₀ • " if obj.get("estudo_apoio") and not sol.get("rever_envoltoria") else "")+sol["status"])
    st.write(sol["orientacao"])
    for texto in sol["avisos"]:
        st.caption(texto)
    local=obj["r29"]
    st.markdown("#### Corte, arruelas e metal-base")
    st.write(local["status"])
    if not local["Vsd_kN"]:
        st.caption("Sem corte, o índice de interação ainda considera a tração nas hastes.")
    if local["Vsd_kN"] and not local["acoplado"]:
        st.info("Use **Editar uma cópia deste caso** e **Resolver pelo MEF** para refazer o equilíbrio. "
                "O caso Bt44_5 já contém os dois caminhos de corte calculados.")
    rotulo_transf = "Transferência" if local["Vsd_kN"] else "Interação nas hastes"
    for col,(k,rotulo) in zip(st.columns(3),[("Utransf",rotulo_transf),("Uarruela","Arruela superior"),("Umetal","Metal-base")]):
        col.markdown(f"**{rotulo}**  ·  {indice_solda(local[k])}")
        if local[k] > 1:
            col.error("Rever " + rotulo.lower() + ".")
    acrit=max(local["arruelas"],key=lambda a:a["U"])
    mcrit=local["metal"]["critico"]
    st.caption(f"Arruela H{acrit['haste']} • {acrit['critico']}. Metal-base • {mcrit['parte']}, "
               f"{mcrit['secao']}, {mcrit['controle']}.")
    if soldada:
        st.caption(f"Solda da arruela • índice {indice_solda(max(a['Usolda'] for a in local['arruelas']))}. "
                   f"Perna da arruela de {f(acrit['perna_min_mm'],1)} a {f(acrit['perna_max_mm'],1)} mm "
                   "para a geometria nominal. Confirmar a solda pela resistência.")
    if local["Umetal"] > 1:
        st.warning("O metal-base governa ao menos um controle local. Aumentar só o filete do perfil "
                   "pode ser insuficiente. Rever também a seção identificada.")
    for aviso in local["avisos"]:
        st.warning(aviso)
    _comparar(referencia,p,detalhe29)
    if r["Uel"] > 1:
        st.error("A haste supera a referência de escoamento de cálculo.")
    if r["VM"] > 1:
        st.error("A chapa supera a referência elástica de von Mises linearizada.")
    if z["U"] > 1:
        st.error(
            "A envoltória local de ancoragem supera 1. Confira os modos e a contribuição dos subconjuntos."
        )
    if z["U"] > 1 and z["U_sem_subconjuntos_cone"] <= 1:
        st.info("Apenas a inclusão dos subconjuntos do cone leva a envoltória acima de 1. "
                "Sem essa triagem adicional, " + equacao_indice("U", z["U_sem_subconjuntos_cone"]) + ".")
    for x in z["pendencias"]:
        st.warning(x)
    v = a11(obj, anc)
    medidas = linhas(v)
    recomendacoes = notas(v)
    figs=dict(painel.imagens(obj,anc),cotado=png)
    st.subheader("Mapas e detalhes")
    painel.desenhos(figs,obj)
    if op == "Campanha calculada":
        painel.quadro(medidas,recomendacoes,v)
    st.subheader("Verificações por componente")
    t1, t2, t3, t4, t5 = st.tabs(
        ["Concreto e ancoragem", "Armadura", "Hastes, arruelas e chapa", "Soldas", "Premissas"]
    )
    with t1:
        st.write(
            "Concreto fissurado, sem crédito de armadura. Demanda total de tração nas hastes de **"
            + f(anc["Ttotal_kN"], 2)
            + " kN**."
        )
        if g:
            st.write(
                f"Grupo {g['hastes']}   •   Tração {f(g['T_kN'], 2)} kN   •   Resistência do cone {f(g['phi_Ncb_kN'], 2)} kN   •   h′ = {f(g['hef_calc_mm'], 2)} mm"
            )
            st.table(
                [
                    {"Projeção na profundidade de cálculo": k, "Área (mm²)": f(x, 1)}
                    for k, x in [
                        ("Soma sem sobreposição", g["n"] * g["ANco_mm2"]),
                        ("União sem duplicar", g["uniao_livre_mm2"]),
                        ("Recorte no contorno do fuste", g["ANc_mm2"]),
                    ]
                ]
            )
            st.caption(
                "Fatores de borda e excentricidade de "
                + f(g["psi_ed"])
                + " e "
                + f(g["psi_ec"])
                + ". O grupo mantém "
                + f(100 * g["fracao_isoladas"], 1)
                + "% da resistência de hastes isoladas a plena profundidade, sem bordas."
            )
            if g["hastes"] != crit["hastes"]:
                st.info(
                    f"A projeção crítica das hastes {crit['hastes']} leva o índice do cone de {indice_solda(g['U'])} a {indice_solda(crit['U'])}. Confira a triagem de subconjuntos e eventuais hastes em transição."
                )
        if b:
            st.write(
                f"Borda crítica {b['face']}    •    {b['caso'].replace('_', ' ')}    •    {f(b['Vsd_kN'], 2)} / {f(b['Vrd_kN'], 2)} kN"
            )
        rotulos = {
            "cone": "Cone com triagem de grupos",
            "arrancamento": "Arrancamento sob a porca",
            "lateral": "Ruptura lateral",
            "borda_normal": "Corte normal à face",
            "borda_paralela": "Corte paralelo à face",
            "pryout": "Pryout",
            "aco_N": "Aço em tração • ACI",
            "aco_V": "Aço em corte • ACI",
        }
        st.table([{"Modo": rotulos[k], "Índice": indice_solda(v)} for k, v in z["modos"].items()])
        st.write(
            f"{equacao_indice('UN', z['UN'])}   •   {equacao_indice('UV', z['UV'])}   •   "
            f"{equacao_indice('Envoltória', z['U'])}. Se ambos excedem 0,20, conferir também (UN + UV)/1,20."
        )
        a = anc["apoio"]
        st.write(
            f"Pressão média no apoio = {f(a['media_MPa'], 2)} MPa. Referência = {f(a['limite_MPa'], 2)} MPa. "
            + a["nota"]
        )
        if a["estado"] == "sem_contato":
            st.caption(a["mensagem"])
        elif texto_apoio(a):
            st.write(texto_apoio(a))
            st.caption("Teste necessário de equilíbrio no retângulo da chapa, sem ganho por confinamento. "
                       "O limite inferior não verifica as pressões em cada região de contato.")
    with t2:
        st.write(
            "A Tabela 18 corrigida traz mínimos para sua solução padronizada. Exige projeto pela NBR 6118. A armadura geral do fuste não recebe crédito automático."
        )
        st.write(
            f"Referência para **100% da tração** com φ = 0,75 e fy = 420 MPa. Área teórica total de **{f(z['As'], 1)} mm²**, antes do detalhamento."
        )
        st.table(
            [
                {"Haste": j + 1, "As teórica (mm²)": f(x, 2)}
                for j, x in enumerate(anc["armadura"]["As_por_haste_mm2"])
            ]
        )
        st.caption(
            "A distribuição é decisiva. Contar apenas ramos independentes com caminho de forças demonstrado, livres da demanda de flexão do fuste, desenvolvidos dos dois lados da ruptura e capazes de equilibrar as excentricidades."
        )
        if obj.get("estudo_apoio"):
            st.caption("As áreas acima correspondem a k₀. A alternativa abaixo compara todas as quatro rigidezes.")
        st.markdown("#### Comparação com armadura dedicada em tração")
        fy = st.number_input(
            "fy efetivo da armadura (MPa)",
            min_value=100.0,
            max_value=420.0,
            value=420.0,
            key="fy" + n,
        )
        areas = [
            col.number_input(
                f"As efetiva {i + 1} (mm²)",
                min_value=0.0,
                value=0.0,
                key=n + "a" + str(i),
            )
            for i, col in enumerate(st.columns(4))
        ]
        ver = st.checkbox(
            "O projeto de concreto comprova os ramos efetivos e o desenvolvimento dos dois lados da ruptura",
            key="comprova"
            + str(
                (
                    n,
                    p,
                    r["N"],
                    r["Mx"],
                    r["My"],
                    r["Vx"],
                    r["Vy"],
                    r["diametro"],
                    r["t"],
                    r["hef"],
                    r["Tmax"],
                    fy,
                    areas,
                )
            ),
        )
        if ver:
            try:
                alt = armadura_dedicada(obj, anc, areas, fy, ver)
                st.write(alt["nota"])
                (st.error if alt["U"] > 1 else st.info)(resumo_armadura(alt))
                if alt.get("cenarios"):
                    cab, dados = tabela_armadura(alt)
                    st.table([dict(zip(cab,linha)) for linha in dados])
                    st.caption("Áreas máximas por haste, de 1 a 4, em mm² para o fy escolhido • " +
                               " / ".join(f(x, 2) for x in alt["As_max_por_haste_mm2"]))
                st.write(
                    f"Alternativa com armadura    •    {equacao_indice('UN', alt['UN'])}    •    "
                    f"{equacao_indice('UV', alt['UV'])}    •    {equacao_indice('U', alt['U'])}"
                )
            except ValueError as exc:
                st.warning(str(exc))
    with t3:
        if anc["r30"]["cenarios"]:
            _tabelar_corte(anc)
        st.markdown("#### Distribuição original e resistências locais")
        for titulo,cab,corpo in tabelas29(obj):
            st.markdown("**"+titulo+"**")
            st.dataframe([dict(zip(cab,row)) for row in corpo],hide_index=True,width="stretch")
        with st.expander("Hipóteses, equações e valores das resistências"):
            for texto in textos29(obj):
                st.write(texto)
        st.markdown("#### Esforços combinados e contato")
        st.dataframe(
            [
                {
                    "Haste": h["haste"],
                    **{
                        k: indice_solda(h[k]) if k in ("Uel", "interacao", "Ufuro") else f(h[k])
                        for k in [
                            "x_mm",
                            "y_mm",
                            "T_kN",
                            "Vx_kN",
                            "Vy_kN",
                            "V_kN",
                            "Uel",
                            "interacao",
                            "Ufuro",
                        ]
                    },
                }
                for h in obj["hastes"]
            ],
            hide_index=True,
            width="stretch",
        )
        st.caption(
            "Uel inclui flexão, tração e corte na raiz. A interação de ruptura do aço e a pressão no furo são referências auxiliares. Ufuro refere-se à arruela soldada ou, com arruela solta, à placa."
        )
        st.table(
            [
                {
                    "Seção": h["secao"],
                    "σ local / (fy/1,10)": indice_solda(h["U_sigma_local_ref"]),
                    "Corte local": indice_solda(h["U_tau_local_ref"]),
                }
                for h in obj["metal"]["locais_W"] + obj["metal"]["faixas_chapa"]
            ]
        )
    with t4:
        st.markdown("#### Transferência integral pelas soldas")
        if obj["cordoes"]:
            st.markdown("**Filetes E70**")
            st.write("Uq usa a resultante vetorial de cada estação por comprimento tributário, conforme a "
                     "Tabela 9, nota d, da ABNT NBR 8800:2024. Uloc verifica adicionalmente o pico na garganta. "
                     "Um excesso em qualquer controle exige rever o detalhe.")
            st.caption("qRd = 0,60 × 485 × a / (1,35 × 1000) em kN/mm, com a = perna / √2. "
                       "Consulte as faixas e as interfaces na aba de hastes, arruelas e chapa.")
            st.dataframe(
                [{"Cordão": c["cordao"], "Perna (mm)": f(c["perna"],1), "L (mm)": f(c["compr_mm"],1),
                  "qSd máx. (kN/mm)": f(c["Uq"]*c["qrd_kN_mm"]), "qRd (kN/mm)": f(c["qrd_kN_mm"]),
                  "Uq": indice_solda(c["Uq"]), "Uloc": indice_solda(c["Utracao"])}
                 for c in obj["cordoes"]], hide_index=True, width="stretch")
        if pt:
            st.markdown("**Penetração total**")
            st.write("A solução acopla perfil e placa nas faces fundidas. As forças e os momentos de cada parte "
                     "definem uma distribuição linear de referência na seção. O pico local da face varia com a malha.")
            st.caption("Un e Uv são os máximos independentes de |σ|/σRd e τ/τRd. UPT usa a raiz da soma dos "
                       "quadrados no mesmo ponto. Essa interação é uma triagem adicional. "
                       "σRd = 250/1,10 MPa e τRd = 0,60 σRd.")
            st.dataframe(
                [{"Parte": c["nome"], "Área (mm²)": f(c["area_mm2"],1), "Fz (kN)": f(c["F_kN"][2],2),
                  "Un": indice_solda(c["Un"]), "Uv": indice_solda(c["Uv"]), "UPT": indice_solda(c["Umax"]),
                  "Pico local": indice_solda(c["U_pico_pt"])} for c in pt["partes"]],
                hide_index=True, width="stretch")
            with st.expander("Hipóteses e condições de execução da penetração total"):
                for texto in pt["premissas"]:
                    st.write(texto)
        itens = mapa_solda.selecoes(obj)
        padrao = mapa_solda.critico(obj)
        j = st.selectbox("Cordão" if not pt else "Trecho de solda", itens, index=itens.index(padrao),
                         key="w250_cordao_"+n+("_"+sol["modo"] if pt else ""))
        st.image(figs["solda"] if j==padrao else mapa_solda.figura(obj,anc,j),width="stretch")
        st.caption("A seleção afeta apenas esta vista. As memórias mantêm o trecho com maior Uloc ou UPT.")
        pontos = [x for x in obj["estacoes"] if x["cordao"] == j]
        if pontos:
            import altair
            import pandas as pd
            registros = [[x["s"], rotulo, x[k]] for x in pontos for rotulo,k in
                         (("Uq por comprimento","Uq"),("Uloc na garganta","Umax"))]
            registros.extend([[x["s"], "Limite", 1.] for x in (pontos[0],pontos[-1])])
            df = pd.DataFrame(registros, columns=["s", "Controle", "U"])
            cores = altair.Scale(domain=["Uq por comprimento", "Uloc na garganta", "Limite"],
                                 range=["#2866B1", "#008073", "#CC5928"])
            grafico = altair.Chart(df).mark_line(strokeWidth=2.2).encode(
                x=altair.X("s:Q", title="Posição no cordão (mm)"),
                y=altair.Y("U:Q", title="Índice"),
                color=altair.Color("Controle:N", scale=cores, legend=altair.Legend(orient="top",title=None)),
                tooltip=["Controle:N", altair.Tooltip("s:Q", format=".2f"),altair.Tooltip("U:Q", format=".4f")],
            ).properties(height=245)
            with st.expander("Consultar valores na curva interativa"):
                st.altair_chart(grafico, width="stretch")
    with t5:
        for tx in premissas(obj, anc):
            st.markdown("- " + tx)
        st.caption(
            f"Resíduos de equilíbrio nas soldas de {r['errF']:.2e} N e {r['errM']:.2e} N·mm."
        )
    st.subheader("Memória de cálculo")
    st.caption("Resumo com índices, mapas e premissas. A completa inclui também verificações por componente, medidas e equações. "
               "O nome do projeto é editável no painel lateral.")
    exp = dict(
        obj,
        ancoragem=anc, projeto=titulo_mc if pacote_lote else projeto, revisao="R31", mapa_chapa=bool(figs["mef"]),
        armadura_alternativa=alt,
        premissas=premissas(obj, anc),
        medidas=medidas,
        recomendacoes=recomendacoes,
    )
    if figs["mef"] and "campos" not in exp:
        exp["campos"]=painel.mapa_mef.obter(obj)
    a, b = st.columns(2)
    for col, curta in [(a, False), (b, True)]:
        tipo = "Resumida" if curta else "Completa"
        col.download_button(
            "Word • " + tipo.lower(),
            word(obj, anc, alternativa=alt, curta=curta, projeto=titulo_mc, figuras=figs),
            prefixo + n + "_" + tipo + ".docx",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            on_click="ignore",
        )
    c1, c2 = st.columns(2)
    c1.download_button(
        "Memória com premissas",
        (
            memoria(obj, anc, alt)
            + ("\n\n## Alertas do detalhe\n\n" + "\n\n".join(avisos) if avisos else "")
            + "\n\n## Recomendações\n\n"
            + "\n\n".join(recomendacoes)
        ).encode("utf8"),
        prefixo + n + ".md",
        "text/markdown",
    )
    c2.download_button(
        "Resultados completos",
        json.dumps(exp, allow_nan=False, ensure_ascii=False, indent=1).encode("utf8"),
        prefixo + n + ".json",
        "application/json",
    )
