"""Estudo local MEF da placa sem enrijecedores. Não libera a ligação."""

from threading import Lock
from lro.base_medidas import a11, linhas, notas
from lro.base_w250_mc import word
from . import painel, mapa_solda
from .dados import casos_integral, ler, correspondente, adicionais
from .modelo.redistribuicao import incorporar
import streamlit as st
import os, json, subprocess, sys
from pathlib import Path
from .modelo.ancoragem import avaliar, armadura_dedicada, cenarios
from .modelo.premissas import memoria, premissas, indice_solda, texto_apoio

m = Path(__file__).resolve().parent / "modelo"


def f(x, n=3):
    return "—" if x is None else f"{x:.{n}f}".replace(".", ",")


@st.cache_resource(show_spinner=False)
def fila_w250():
    return Lock()


def disponivel():
    """Espaço remanescente no contêiner de produção quando o limite é conhecido."""
    for a, b in [
        ("memory.max", "memory.current"),
        ("memory/memory.limit_in_bytes", "memory/memory.usage_in_bytes"),
    ]:
        try:
            root = Path("/sys/fs/cgroup")
            return int((root / a).read_text()) - int((root / b).read_text())
        except (ValueError, OSError):
            pass
    return None


def mef(p, forcar=False):
    pronto = None if forcar else correspondente(p)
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
        livre = disponivel()
        if (
            livre is not None
            and livre < (2600 if any(p["acoes"][1:]) else 1200) * 1024**2
        ):
            raise ValueError(
                "Memória disponível insuficiente para uma nova malha 3D. Use os casos calculados ou rode o app localmente com o mesmo arquivo de ações."
            )
        try:
            x = subprocess.run(
                [sys.executable, str(m / "execucao.py")],
                cwd=m,
                input=json.dumps(p).encode(),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env={**os.environ, "PYTHONUTF8": "1"},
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


def render():
    st.caption(
        "W 250 × 44,8   /   A572 Gr. 50    •    A36    •    E70    •    F1554 Gr. 55    /    R20"
    )
    st.warning(
        "**Em validação. Sem aprovação automática.** Conferir redistribuição nos filetes e pressão de apoio. O corte supõe contato simultâneo das quatro hastes, arruelas soltas e atrito nulo."
    )
    p,projeto=painel.concreto()
    st.caption(f"**Fuste**  {f(p['bx'],1)} × {f(p['by'],1)} × {f(p['h'],1)} mm  ·  "
               f"fck {f(p['fck'],1)} MPa  ·  f′c {f(p['fc_aci'],1)} MPa  ·  Graute {f(p['graute'],1)} MPa. "
               "Edite o projeto, o fuste e os materiais no painel lateral.")
    st.caption("N positivo comprime e negativo traciona. Mx atua no eixo forte, paralelo às mesas. My atua no eixo fraco. "
               "Forças em kN e momentos em kN·m. Momentos físicos (−Mx, −My, 0).")
    ids = casos_integral() + list(adicionais())
    op = st.radio(
        "Origem dos esforços",
        (["Campanha calculada"] if ids else []) + ["Nova combinação"],
        horizontal=True,
        key="w250_origem",
    )
    if op == "Campanha calculada":
        lista=painel.casos_disponiveis(ids)
        campos_disponiveis=painel.mapa_mef.disponiveis()
        rotulos={k:painel.descrever(k,campos_disponiveis) for k in lista}
        n = st.selectbox("Caso calculado",lista,key="w250_caso",format_func=rotulos.get,
              index=painel.lembrar("w250_caso",lista),
              help="Pesquise pelo código, pela ação ou pela espessura da placa. H, I, J e M identificam as malhas.")
        painel.guardar("w250_caso","w250_com_mapa")
        obj=ler(n)
    else:
        nome,acoes=painel.acoes_livres()
        c = st.columns(4)
        op_t=[19,22,25,32,38,44.5,50,63]
        t = c[0].selectbox(
            "Espessura da chapa (mm)", op_t,index=painel.lembrar("w250_tp",op_t,3),
            key="w250_tp",help="As espessuras disponíveis correspondem às malhas do estudo."
        )
        d = c[1].selectbox("Filete das mesas (mm)", [6,8,10], index=painel.lembrar("w250_d",[6,8,10],2),key="w250_d")
        tipos = {"D38": "1½″", "D32": "1¼″", "D44": "1¾″ • placa ampliada"}
        tipo = c[2].selectbox("Chumbadores", list(tipos), format_func=tipos.get,key="w250_tipo",index=painel.lembrar("w250_tipo",list(tipos)))
        hef = c[3].number_input("Embutimento efetivo (mm)", 100.0, 635.0, st.session_state.get("ultimo_w250_hef",400.0), 10.0,key="w250_hef",help="Faixa numérica do estudo de 100 a 635 mm. Não é um intervalo normativo.")
        with st.expander("Hipóteses do modelo"):
            co = st.columns(3)
            i = co[0].selectbox(
                "Malha e recuo",
                [8, 9, 10] if d == 10 else [13],index=painel.lembrar("w250_terminacao10",[8,9,10]) if d==10 else 0,key="w250_terminacao10" if d==10 else "w250_terminacao6",
                format_func={
                    8: "H • 0,75 mm",
                    9: "I • 0,375 mm",
                    10: "J • recuo 5 mm",
                    13: "M • raio refinado",
                }.get,
            )
            escala = co[1].selectbox("Rigidez × G/a", (1.0, 0.5, 2.0),key="w250_escala",index=painel.lembrar("w250_escala",[1.,.5,2.]))
            curta = co[2].checkbox("Limitar trecho axial no concreto a 180 mm",value=st.session_state.get("ultimo_w250_curta",False),key="w250_curta")
            st.caption(
                "O trecho axial altera a rigidez da haste. A profundidade física até a face superior da porca rege os cálculos de concreto. A chapa permanece apoiada em base rígida unilateral."
            )
        painel.guardar("w250_tp","w250_d","w250_tipo","w250_hef","w250_presets","w250_curta","w250_escala",
                       "w250_terminacao10" if d==10 else "w250_terminacao6")
        args = dict(
            acoes=acoes, t=t, d=d, tipo=tipo, i=i, hef=hef, escala=escala, curta=curta
        )
        detalhe=painel.medidas_previas(tipo,t,d,hef,curta,p)
        impedimento=painel.validar(args,p,detalhe)
        if impedimento:st.warning(impedimento)
        st.download_button(
            "Salvar entradas do MEF",
            json.dumps(args, indent=2),
            "entrada_W250.json",
            "application/json",
            on_click="ignore",
        )
        st.caption(
            "A resolução de uma nova combinação pode levar alguns minutos. Alterar as dimensões do fuste depois de resolver dispensa repetir o MEF."
        )
        if st.button("Resolver pelo MEF", type="primary",disabled=bool(impedimento)) and not impedimento:
            st.session_state.pop("w250_calculado", None)
            try:
                with st.spinner("Calculando a distribuição das forças e os contatos…"):
                    st.session_state.w250_calculado = (args, mef(args))
            except ValueError as e:
                st.error(str(e))
        if "w250_calculado" not in st.session_state:
            st.stop()
        ant, obj = st.session_state.w250_calculado
        if ant != args:
            st.info("Entradas modificadas. Recalcule a combinação.")
            st.stop()
        n = obj["resumo"]["id"]
        if n=="Livre":
            n="Nova_"+nome
            obj=dict(obj,resumo=dict(obj["resumo"],id=n))
    try:
        if obj.get("redistribuicao", {}).get("versao") != "R19":
            obj = incorporar(obj)
        red = obj["redistribuicao"]
    except (ValueError, ArithmeticError, KeyError) as exc:
        st.error(f"Sem resultado de solda verificado. {exc}")
        st.stop()
    r = obj["resumo"]
    dim = "410 × 550" if r["tipo"] == "D44" else "340 × 470"
    st.subheader(
        f"{n}    /    chapa {dim} × {painel.fmt(r['t'])} mm    /    filetes {r['d']} e 6 mm"
    )
    st.write(
        "    ·    ".join(
            k + " = " + f(r[k], 3) + (" kN·m" if k.startswith("M") else " kN")
            for k in ["N", "Mx", "My", "Vx", "Vy"]
        )
    )
    st.caption(
        f"Malha {r['malha']}  •  rigidez {r['escala']:g} G/a  •  recuo {painel.fmt(r['recuo'])} mm  •  haste Ø{f(r['diametro'], 3)} mm  •  furo Ø{r['furo']:g} mm  •  arruela {r['arruela']:g} × {r['arruela']:g} × {painel.fmt(r['ta'])} mm  •  graute {r['graute']:g} mm  •  hef {r['hef']:g} mm  •  Le {painel.fmt(r['Le'])} mm"
    )
    try:
        anc = avaliar(obj, **p)
    except ValueError as e:
        st.error(str(e))
        st.stop()
    obj=painel.campo_campanha(obj,mef)
    z = anc["painel"]
    g = z["grupo"]
    crit = z["critico"]
    b = z["borda"]
    alt = None
    for col, (txt, val) in zip(
        st.columns(5),
        [
            ("Solda • Uq elástico", r["Uq"]),
            ("Haste • Uel", r["Uel"]),
            ("Chapa • VM", r["VM"]),
            ("Cone • grupo", g["U"] if g else None),
            ("Ancoragem • envoltória", z["U"]),
        ],
    ):
        col.metric(txt, "—" if val is None else indice_solda(val))
    st.caption(
        f"Filetes • pico elástico por comprimento {indice_solda(r['Uq'])}  /  pico na garganta {indice_solda(r['Utr'])}"
        f"  /  U estático condicional {indice_solda(red['Usup'])} em {red['cordao']}."
    )
    aviso = {"insuficiente": st.error, "indeterminado": st.warning,
             "condicionado": st.warning, "sem_excesso": st.info}
    aviso[red["estado"]](red["mensagem"])
    if red["leitura"] == "requer_redistribuicao":
        st.caption("A distribuição elástica não demonstra a resistência por comprimento. Usup é uma hipótese estática.")
    if max(r[k] for k in ("W_Usigma_local_ref", "W_Utau_local_ref",
                          "faixa_Usigma_local_ref", "faixa_Utau_local_ref")) > 1:
        st.warning("A referência local do metal-base supera 1. Confira as faixas do perfil e da chapa.")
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
                "Sem essa triagem adicional, U = " + indice_solda(z["U_sem_subconjuntos_cone"]) + ".")
    for x in z["pendencias"]:
        st.warning(x)
    v = a11(obj, anc)
    medidas = linhas(v)
    recomendacoes = notas(v)
    figs=painel.imagens(obj,anc)
    st.subheader("Mapas e detalhes")
    painel.desenhos(figs,obj)
    painel.quadro(medidas,recomendacoes,v)
    st.subheader("Verificações por componente")
    t1, t2, t3, t4, t5 = st.tabs(
        ["Concreto e ancoragem", "Armadura", "Hastes e chapa", "Soldas", "Premissas"]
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
                    f"A triagem adicional do subconjunto {crit['hastes']} eleva U de {f(g['U'])} para {f(crit['U'])}. É uma verificação conservadora da R11 a ser examinada separadamente."
                )
        if b:
            st.write(
                f"Borda crítica {b['face']}    •    {b['caso'].replace('_', ' ')}    •    {f(b['Vsd_kN'], 2)} / {f(b['Vrd_kN'], 2)} kN"
            )
        rotulos = {
            "cone": "Cone com triagem dos subconjuntos",
            "arrancamento": "Arrancamento sob a porca",
            "lateral": "Ruptura lateral",
            "borda_normal": "Corte normal à face",
            "borda_paralela": "Corte paralelo à face",
            "pryout": "Pryout",
            "aco_N": "Aço em tração • ACI",
            "aco_V": "Aço em corte • ACI",
        }
        st.table([{"Modo": rotulos[k], "Índice": f(v)} for k, v in z["modos"].items()])
        st.write(
            f"UN = {f(z['UN'])}   •   UV = {f(z['UV'])}   •   Envoltória = {f(z['U'])}. Se ambos excedem 0,20, conferir também (UN + UV)/1,20."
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
                st.write(
                    f"Alternativa com armadura    •    UN = {f(alt['UN'])}    •    UV = {f(alt['UV'])}    •    U = {f(alt['U'])}"
                )
            except ValueError as exc:
                st.warning(str(exc))
    with t3:
        st.dataframe(
            [
                {
                    "Haste": h["haste"],
                    **{
                        k: f(h[k])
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
            "Uel inclui flexão, tração e corte na raiz. A interação de ruptura do aço e a pressão no furo são referências auxiliares. Não há resistência de arruela soldada."
        )
        st.table(
            [
                {
                    "Seção": h["secao"],
                    "σ local / (fy/1,10)": f(h["U_sigma_local_ref"]),
                    "Corte local": f(h["U_tau_local_ref"]),
                }
                for h in obj["metal"]["locais_W"] + obj["metal"]["faixas_chapa"]
            ]
        )
    with t4:
        st.markdown("#### Transferência integral pelas soldas")
        st.info("A Tabela 9, nota d, compara forças por comprimento. Uloc é o pico pontual na garganta. "
                "As verificações do metal-base são parciais.")
        st.write(
            "A força e o momento de cada cordão vêm do MEF elástico. O método da R17 redistribui as tensões "
            "dentro da respectiva garganta, conservando as seis componentes. Cada cordão resiste à sua parcela."
        )
        st.caption(
            "E70 • qRd = 0,60 × 485 × a / (1,35 × 1000), em kN/mm, com a = perna / √2. "
            "Tabela 9 da ABNT NBR 8800:2024. O modelo de redistribuição é uma hipótese de cálculo."
        )
        st.dataframe(
            [{"Cordão": c["cordao"], "L (mm)": f(c["L_mm"], 1),
              "Uq elástico": indice_solda(c["Uq_el"]), "U local elástico": indice_solda(c["Ulocal_el"]),
              "qSd redistrib. (kN/mm)": f(c["qSd"]), "qRd (kN/mm)": f(c["qRd"]),
              "U por comprimento": indice_solda(c["Ulinha"]), "U estático": indice_solda(c["Usup"])}
             for c in red["cordoes"]], hide_index=True, width="stretch",
        )
        st.write(
            "O índice por comprimento usa a resultante em cada faixa da solda. O índice estático inclui a "
            "flexão local através da garganta e governa a triagem. O pico elástico permanece como controle."
        )
        itens = [c["cordao"] for c in red["cordoes"]]
        j = st.selectbox("Cordão", itens, index=itens.index(r["cordao"]),key="w250_cordao_"+n)
        st.image(figs["solda"] if j==r["cordao"] else mapa_solda.figura(obj,anc,j),width="stretch")
        st.caption("As memórias registram sempre o cordão de maior Uq elástico. A seleção acima afeta apenas esta vista.")
        detalhe = next(c for c in red["cordoes"] if c["cordao"] == j)
        st.caption(
            f"{j}  •  menor pico possível entre {f(detalhe['Uinf'],4)} e {f(detalhe['Usup'],4)}. "
            f"Distribuição linear de referência {f(detalhe['Uafim'],4)}. "
            "A faixa delimita o erro da aproximação estática, sem medir a incerteza física."
        )
        import altair as altair
        import pandas as pd
        from math import hypot
        registros = []
        for x in obj["estacoes"]:
            if x["cordao"] == j:
                registros.append([x["s"], "Elástico", x["Uq"]])
        for i, q in enumerate(detalhe["q_xyz_kN_mm"]):
            for borda in (i, i + 1):
                registros.append([borda * detalhe["L_mm"] / detalhe["n"], "Redistribuído",
                                   hypot(*q) / detalhe["qRd"]])
        for s0 in (0., detalhe["L_mm"]):
            registros.append([s0, "Limite", 1.0])
        df = pd.DataFrame(registros, columns=["s", "Modelo", "U"])
        df["ordem"] = range(len(df))
        cores = altair.Scale(domain=["Elástico", "Redistribuído", "Limite"],
                             range=["#2866B1", "#008073", "#CC5928"])
        grafico = altair.Chart(df).mark_line(strokeWidth=2.2).encode(
            x=altair.X("s:Q", title="Posição no cordão (mm)"),
            y=altair.Y("U:Q", title="Índice por comprimento"),
            color=altair.Color("Modelo:N", scale=cores, legend=altair.Legend(orient="top",title=None)),
            order="ordem:Q", tooltip=["Modelo:N", altair.Tooltip("s:Q", format=".2f"),
                                      altair.Tooltip("U:Q", format=".4f")],
        ).properties(height=245)
        with st.expander("Consultar valores na curva interativa"):
            st.altair_chart(grafico, width="stretch")
        with st.expander("Equilíbrio e limites da redistribuição"):
            st.write(
                "Este cálculo busca o menor pico de tensão que equilibra as ações em cada cordão. "
                "O limite inferior usa trabalho virtual. O superior usa um campo equilibrado de tensões. "
                "Se a faixa contiver 1, o resultado é inconclusivo. Não se aplica limite de deformação importado."
            )
            st.caption(
                f"Resíduos do conjunto em relação às ações externas de {red['erroF_N']:.2e} N "
                f"e {red['erroM_Nmm']:.2e} N·mm. Os vetores por faixa constam do JSON."
            )
    with t5:
        for tx in premissas(obj, anc):
            st.markdown("- " + tx)
        st.caption(
            f"Erros de equilíbrio nas gargantas de {r['errF']:.2e} N e {r['errM']:.2e} N·mm."
        )
    st.subheader("Memória de cálculo")
    st.caption("Resumo com índices, mapas e premissas. A completa inclui também verificações por componente, medidas e equações. "
               "O nome do projeto é editável no painel lateral.")
    exp = dict(
        obj,
        ancoragem=anc, projeto=projeto, revisao="R20", mapa_chapa=bool(figs["mef"]),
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
            word(obj, anc, alternativa=alt, curta=curta, projeto=projeto, figuras=figs),
            "W250_R20_" + n + "_" + tipo + ".docx",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            on_click="ignore",
        )
    c1, c2 = st.columns(2)
    c1.download_button(
        "Memória com premissas",
        (
            memoria(obj, anc, alt)
            + "\n\n## Recomendações\n\n"
            + "\n\n".join(recomendacoes)
        ).encode("utf8"),
        "W250_R20_" + n + ".md",
        "text/markdown",
    )
    c2.download_button(
        "Resultados completos",
        json.dumps(exp, allow_nan=False, ensure_ascii=False, indent=1).encode("utf8"),
        "W250_R20_" + n + ".json",
        "application/json",
    )
