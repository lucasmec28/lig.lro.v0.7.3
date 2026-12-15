"""Estudo local MEF da placa sem enrijecedores. Não libera a ligação."""

from threading import Lock
from lro.base_medidas import a11, linhas, notas
from lro.base_w250_mc import word
from .dados import casos, ler, correspondente
import streamlit as st
import os, json, subprocess, sys
from pathlib import Path
from .modelo.ancoragem import avaliar, armadura_dedicada, cenarios
from .modelo.premissas import memoria, premissas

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


def mef(p):
    pronto = correspondente(p)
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
        "W 250 × 44,8   /   A572 Gr. 50    •    A36    •    E70    •    F1554 Gr. 55    /    R11"
    )
    st.warning(
        "Estudo local sem aprovação automática. Arruelas soltas, quatro hastes com contato simultâneo idealizado e atrito nulo. A transmissão real do corte depende da montagem. A rigidez da junta e a pressão de contato ainda exigem verificação."
    )
    ids = casos()
    op = st.radio(
        "Origem dos esforços",
        (["Campanha calculada"] if ids else []) + ["Nova combinação"],
        horizontal=True,
        key="w250_origem",
    )
    st.sidebar.markdown("#### Convenção de sinais")
    st.sidebar.write(
        "Ações de cálculo no plano médio da placa. X paralelo às mesas. N positivo comprime. Momentos físicos (−Mx, −My, 0)."
    )
    if op == "Campanha calculada":
        n = st.selectbox(
            "Caso calculado",
            ids,
            key="w250_caso",
            help="B inclui flexão biaxial, tração e corte. T1 aplica tração centrada. C1 aplica compressão centrada. Os sufixos identificam a espessura ou a variação de detalhe.",
        )
        obj = ler(n)
    else:
        presets = {
            "B": (-100.0, 15 / 2**0.5, 15 / 2**0.5, 12.0, -16.0),
            "T1": (-160.0, 0.0, 0.0, 0.0, 0.0),
            "C1": (600.0, 0.0, 0.0, 0.0, 0.0),
            "Livre": (0.0,) * 5,
        }
        nome = st.radio("Valores de partida", list(presets), horizontal=True)
        acoes = [
            col.number_input(
                k + (" (kN·m)" if k.startswith("M") else " (kN)"),
                value=y,
                format="%.6f",
                key="w250_" + nome + k,
            )
            for k, col, y in zip(
                ("N", "Mx", "My", "Vx", "Vy"), st.columns(5), presets[nome]
            )
        ]
        c = st.columns(4)
        t = c[0].selectbox(
            "Espessura da chapa (mm)", [32, 25, 38, 44.5, 50, 63, 19, 22]
        )
        d = c[1].selectbox("Filete das mesas (mm)", [10, 8, 6])
        tipos = {"D38": "1½″", "D32": "1¼″", "D44": "1¾″ • placa ampliada"}
        tipo = c[2].selectbox("Chumbadores", list(tipos), format_func=tipos.get)
        hef = c[3].number_input("Embutimento efetivo (mm)", 100.0, 635.0, 400.0, 10.0)
        with st.expander("Hipóteses do modelo"):
            co = st.columns(3)
            i = co[0].selectbox(
                "Terminação",
                [8, 9, 10] if d == 10 else [13],
                format_func={
                    8: "H • 0,75 mm",
                    9: "I • 0,375 mm",
                    10: "J • recuo 5 mm",
                    13: "M • raio refinado",
                }.get,
            )
            escala = co[1].selectbox("Rigidez × G/a", (1.0, 0.5, 2.0))
            curta = co[2].checkbox("Limitar trecho axial no concreto a 180 mm")
            st.caption(
                "O trecho axial altera a rigidez da haste. A profundidade física até a face superior da porca rege os cálculos de concreto. A chapa permanece apoiada em base rígida unilateral."
            )
        args = dict(
            acoes=acoes, t=t, d=d, tipo=tipo, i=i, hef=hef, escala=escala, curta=curta
        )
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
        if st.button("Resolver pelo MEF", type="primary"):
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
        n = "Livre"
    r = obj["resumo"]
    dim = "410 × 550" if r["tipo"] == "D44" else "340 × 470"
    st.subheader(
        f"{r['caso']}    /    chapa {dim} × {r['t']} mm    /    filetes {r['d']} e 6 mm"
    )
    st.write(
        "    ·    ".join(
            k + " = " + f(r[k], 3) + (" kN·m" if k.startswith("M") else " kN")
            for k in ["N", "Mx", "My", "Vx", "Vy"]
        )
    )
    st.caption(
        f"Malha {r['malha']}  •  rigidez {r['escala']:g} G/a  •  recuo {r['recuo']} mm  •  haste Ø{f(r['diametro'], 3)} mm  •  furo Ø{r['furo']:g} mm  •  arruela {r['arruela']:g} × {r['arruela']:g} × {r['ta']:g} mm  •  graute {r['graute']:g} mm  •  hef {r['hef']:g} mm  •  Le {r['Le']:g} mm"
    )
    if r["ct"]:
        st.warning(
            "Sensibilidade com contato entre perfil e chapa. Requer preparo compatível das faces."
        )
    st.sidebar.markdown("#### Concreto local")
    ch = st.sidebar.selectbox("Cenário de partida", list(cenarios))
    bx, by, ex, ey = cenarios[ch]
    p = {}
    for key, label, x in [
        ("bx", "Dimensão X (mm)", bx),
        ("by", "Dimensão Y (mm)", by),
        ("ex", "Deslocamento em X (mm)", ex),
        ("ey", "Deslocamento em Y (mm)", ey),
        ("h", "Altura disponível (mm)", 900),
    ]:
        p[key] = st.sidebar.number_input(
            label, value=float(x), step=10.0, key="w250_" + ch + key
        )
    for key, label, x in [
        ("fck", "fck (MPa)", 25.0),
        ("fc_aci", "f’c para ACI (MPa)", 25.0),
        ("graute", "Resistência do graute (MPa)", 50.0),
    ]:
        p[key] = st.sidebar.number_input(label, value=x, step=5.0, key="w250_" + key)
    st.sidebar.caption(
        "Deslocamentos positivos deslocam o centro da placa para +X e +Y em relação ao centro do fuste."
    )
    st.sidebar.caption(
        "Graute expansivo • mínimo recomendado "
        + f(2 * p["fck"], 1)
        + " MPa para este fck."
    )
    try:
        anc = avaliar(obj, **p)
    except ValueError as e:
        st.error(str(e))
        st.stop()
    z = anc["painel"]
    g = z["grupo"]
    crit = z["critico"]
    b = z["borda"]
    alt = None
    for col, (txt, val) in zip(
        st.columns(5),
        [
            ("Solda • Uq", r["Uq"]),
            ("Haste • Uel", r["Uel"]),
            ("Chapa • VM", r["VM"]),
            ("Cone • grupo", g["U"] if g else 0.0),
            ("Ancoragem • envoltória", z["U"]),
        ],
    ):
        col.metric(txt, f(val))
    if r["Uq"] > 1:
        st.error(
            "A solicitação elástica por comprimento supera a resistência da solda."
        )
    if r["Uel"] > 1:
        st.error("A haste supera a referência de escoamento de cálculo.")
    if r["VM"] > 1:
        st.error("A chapa supera a referência elástica de von Mises linearizada.")
    if z["U"] > 1:
        st.error(
            "A envoltória local de ancoragem supera 1. Confira os modos e a contribuição dos subconjuntos."
        )
    for x in z["pendencias"]:
        st.warning(x)
    v = a11(obj, anc)
    medidas = linhas(v)
    recomendacoes = notas(v)
    with st.expander(
        "Medidas adotadas, limites e recomendações • Tabela 18", expanded=False
    ):
        st.caption(
            "Dimensões em mm, salvo indicação em contrário. Cada traço indica um dado ausente ou um limite sem indicação no quadro."
        )
        st.table(
            [
                dict(
                    zip(
                        (
                            "Medida",
                            "Adotado",
                            "Mínimo",
                            "Máximo",
                            "Referência de norma",
                        ),
                        row,
                    )
                )
                for row in medidas
            ]
        )
        for tx in recomendacoes:
            st.write(tx)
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
        st.write(
            "Resistência avaliada após o equilíbrio elástico. Uq compara a força por comprimento. Utr indica o pico na área da garganta, que pode revelar flexão local."
        )
        st.dataframe(
            [
                {
                    "Cordão": c["cordao"],
                    "L (mm)": f(c["compr_mm"], 1),
                    "qSd (kN/mm)": f(c["Uq"] * c["qrd_kN_mm"]),
                    "qRd (kN/mm)": f(c["qrd_kN_mm"]),
                    "Uq": f(c["Uq"]),
                    "Utr": f(c["Utracao"]),
                }
                for c in obj["cordoes"]
            ],
            hide_index=True,
            width="stretch",
        )
        itens = [c["cordao"] for c in obj["cordoes"]]
        j = st.selectbox("Cordão", itens, index=itens.index(r["cordao"]))
        st.line_chart(
            [
                {"s (mm)": x["s"], "Uq": x["Uq"], "Utr": x["Umax"], "Limite de Uq": 1.0}
                for x in obj["estacoes"]
                if x["cordao"] == j
            ],
            x="s (mm)",
            height=250,
        )
    with t5:
        for tx in premissas(obj, anc):
            st.markdown("- " + tx)
        st.caption(
            f"Erros de equilíbrio nas gargantas de {r['errF']:.2e} N e {r['errM']:.2e} N·mm."
        )
    st.subheader("Memória de cálculo")
    projeto = st.text_input(
        "Identificação do projeto", max_chars=120, key="w250_titulo"
    )
    exp = dict(
        obj,
        ancoragem=anc,
        armadura_alternativa=alt,
        premissas=premissas(obj, anc),
        medidas=medidas,
        recomendacoes=recomendacoes,
    )
    a, b = st.columns(2)
    for col, curta in [(a, False), (b, True)]:
        tipo = "Resumida" if curta else "Completa"
        col.download_button(
            "Word • " + tipo.lower(),
            word(obj, anc, alternativa=alt, curta=curta, projeto=projeto),
            "W250_R11_" + n + "_" + tipo + ".docx",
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
        "W250_R11_" + n + ".md",
        "text/markdown",
    )
    c2.download_button(
        "Resultados completos",
        json.dumps(exp, allow_nan=False, ensure_ascii=False, indent=1).encode("utf8"),
        "W250_R11_" + n + ".json",
        "application/json",
    )
