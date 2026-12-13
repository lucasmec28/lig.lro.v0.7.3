"""Formulário nativo da placa W com duas chapas laterais."""
import streamlit as st

from .base_analitica import ANCHORS, DEFAULTS, FAMILY, MATERIALS, SCOPE, SHEAR, calculate, checks, dump_case, load_case, fmt, w_profiles
from .base_analitica_desenho import drawing
from .base_analitica_mc import pdf, word


@st.cache_data(max_entries=20, show_spinner=False)
def _case(data):
    result = calculate(data)
    return result, drawing(result)


@st.cache_data(max_entries=12, show_spinner=False)
def _reports(data):
    result, image = _case(data)
    return [(word(result, short, image), pdf(result, short, image)) for short in (True, False)]


def render():
    st.title(FAMILY)
    st.caption("Ligação em validação · modelo analítico biaxial · placa apoiada sobre graute após a cura.")
    with st.expander("Retomar uma combinação salva"):
        upload = st.file_uploader("Projeto da base com duas laterais", type=["json"], key="baw_input")
        if st.button("Carregar combinação",key="baw_open",disabled=upload is None):
            try:
                loaded=load_case(upload.getvalue())
            except ValueError as exc:
                st.error(str(exc))
                return
            for key in (*DEFAULTS, "local", "eccentric"):
                st.session_state.pop("baw_"+key,None)
            st.session_state["baw_project_record"]=loaded
            st.rerun()
    saved = st.session_state.get("baw_project_record", {})
    c = {**DEFAULTS, **saved}
    def number(container, key, title, step=1., **kw):
        c[key] = container.number_input(title, value=float(c[key]), step=float(step), key="baw_"+key, **kw)
    def choice(container, key, title, options, **kw):
        options = list(options)
        c[key] = container.selectbox(title, options, index=options.index(c[key]), key="baw_"+key, **kw)
    def toggle(title, key, default):
        return st.checkbox(title, value=default, key="baw_"+key)
    project, results, reports = st.tabs(["Dados do projeto", "Desenho e verificações", "Memórias de cálculo"])
    with project:
        c["project"] = st.text_input("Identificação da ligação", value=c["project"], max_chars=120, key="baw_project")
        st.subheader("Esforços de cálculo")
        st.caption("Ações combinadas na face inferior da placa. N positivo comprime. Mx* positivo comprime o lado +y e My* positivo comprime o lado +x. Mz positivo atua de +x para +y.")
        cols = st.columns(3)
        for i, (key, name) in enumerate([("N","N (kN)"),("Mx","Mx* (kN·m)"),("My","My* (kN·m)"),
                                       ("Vx","Vx (kN)"),("Vy","Vy (kN)"),("Mz","Mz (kN·m)")]):
            number(cols[i%3], key, name)
        with st.expander("Perfil, placa e chapas laterais", expanded=True):
            left,right = st.columns(2)
            choice(left, "profile", "Perfil do pilar", w_profiles())
            choice(right, "steel", "Aço das chapas laterais", MATERIALS)
            choice(left, "profile_grade", "Aço do pilar W", MATERIALS[:2])
            choice(right, "plate_grade", "Aço da placa de base", MATERIALS)
            prof = w_profiles()[c["profile"]]
            st.caption(f"Perfil de catálogo · d = {fmt(prof.d,1)} mm · bf = {fmt(prof.bf,1)} mm · tw = {fmt(prof.tw,1)} mm · tf = {fmt(prof.tf,1)} mm.")
            cols = st.columns(3)
            for i,(key,title) in enumerate([("B","Largura B em x (mm)"),("L","Comprimento L em y (mm)"),
                                            ("tp","Espessura da placa (mm)"),("ts","Espessura das laterais (mm)"),
                                            ("h","Altura H das laterais na mesa (mm)"),("flat","Trecho reto do chanfro (mm)")]):
                number(cols[i%3], key, title)
        with st.expander("Soldas de filete · pernas em mm"):
            st.caption("E70 com fw de 485 MPa. Uma linha externa em cada mesa e na base de cada lateral. Duas linhas na alma e na união de cada ponta de mesa à lateral. Confirmar montagem e acesso.")
            cols=st.columns(2)
            for i,(key,title) in enumerate([("leg_flange","Mesa à placa"),("leg_web","Alma à placa"),
                                           ("leg_base","Lateral à placa"),("leg_side","Mesa à lateral")]):
                number(cols[i%2],key,title,.5)
        with st.expander("Chumbadores e bloco de concreto", expanded=True):
            cols = st.columns(3)
            choice(cols[0],"bolt","Haste ASTM A36 · rosca UNC",ANCHORS)
            choice(cols[1],"n","Quantidade de hastes",(4,6,8))
            choice(cols[2],"layout","Disposição em planta",(0,1),format_func=lambda v:("Duas linhas paralelas a y","Duas linhas paralelas a x")[v])
            for i,(key,title) in enumerate([("edge_x","Eixo extremo à borda em x (mm)"),("edge_y","Eixo extremo à borda em y (mm)"),
                                            ("hef","Embutimento efetivo hef (mm)"),("block_x","Largura do bloco em x (mm)"),
                                            ("block_y","Comprimento do bloco em y (mm)"),("depth","Altura do bloco (mm)"),
                                            ("fc","Resistência do concreto f′c (MPa)"), ("grout_fc","Resistência do graute (MPa)")]):
                number(cols[i%3],key,title)
            st.caption(f"Referência do §6.7.1.5(d) para o graute · 2 fck = {fmt(2*c['fc'],1)} MPa. Confirme a compatibilidade do f′c informado com o valor de projeto.")
            a=ANCHORS[c["bolt"]]
            st.caption(f"Tabela 18 · furo da placa Ø {fmt(a.hole,1)} mm · graute {fmt(a.grout,1)} mm · arruela {fmt(a.washer,0)} × {fmt(a.washer,0)} × {fmt(a.washer_t,1)} mm. Meça hef do topo do concreto à face de apoio da porca embutida.")
            st.caption(f"Referências construtivas da tabela corrigida · h₁ = {fmt(a.h1,0)} mm · Nb,mín = {fmt(a.block_min,0)} mm · fck,mín = {fmt(a.fc_min,0)} MPa. O detalhe tabelado inclui armadura mínima do bloco. O cone é calculado com a resistência do concreto fissurado.")
            if toggle("Bloco excêntrico em relação à placa","eccentric",bool(c["cx"] or c["cy"])):
                for col,k in zip(st.columns(2),("cx","cy")):
                    number(col,k,"Centro do bloco em "+k[-1]+" (mm)")
            else:
                c.update(cx=0., cy=0.)
        with st.expander("Hipóteses de rigidez e montagem"):
            st.caption("Os valores iniciais são ilustrativos. Confirme a rigidez do apoio, o comprimento deformável equivalente da haste e a rigidez lateral após o contato para o detalhe do projeto.")
            cols=st.columns(3)
            for col,key,title in zip(cols,("kc","leq","kh"),("Rigidez do apoio kc (N/mm³)","Comprimento equivalente Leq (mm)","Rigidez ao corte kh por haste (kN/mm)")):
                number(col,key,title)
            st.caption(SHEAR)
            c["offsets"]=st.text_area("Desvios de montagem (mm) · Δx Δy por haste, uma linha por haste. Em branco, hastes centradas.",value=c["offsets"],key="baw_offsets")
            if toggle("Verificar também a flexão na raiz da haste","local",c["core"] is not None):
                st.caption("Tome o diâmetro mínimo de raiz da especificação da rosca e o braço lateral efetivo do detalhe. Preencha os dois valores.")
                lc,rc=st.columns(2)
                c["core"]=lc.number_input("Diâmetro mínimo de raiz (mm)",value=c["core"],min_value=0.,key="baw_core")
                c["arm"]=rc.number_input("Braço até a restrição lateral (mm)",value=c["arm"],min_value=0.,key="baw_arm")
                missing=c["core"] is None or c["arm"] is None
            else:
                c.update(core=None, arm=None)
                missing=False
    st.session_state["baw_project_record"]=c
    try:
        if missing:
            raise ValueError("Preencha a raiz da rosca e o braço para calcular a verificação suplementar.")
        s,image=_case(c)
    except ValueError as exc:
        for tab in (project,results,reports):
            tab.error(str(exc))
        return
    extra=s["extra"]
    rows=checks(s)
    peak=max((row for row in rows if row[4] is not None),key=lambda row:row[4])
    summary=f"Maior índice parcial de {fmt(peak[4],3)} em {peak[0].lower()}. "
    summary+=("Há limites ultrapassados. " if peak[4]>1 else "")+"A ligação permanece em verificação."
    fit=extra["fit"]
    with project:
        st.warning(summary)
        if c["layout"]==0:
            lo,hi=fit["edge_min"],fit["edge_max"]
            if hi<lo:
                st.warning(f"Sem espaço transversal para a arruela e a solda. Aumente B para pelo menos {fmt(c['B']+2*(lo-hi),1)} mm antes das tolerâncias adicionais.")
            else:
                st.caption(f"Para hastes externas, distância do eixo à borda em x entre {fmt(lo,3)} e {fmt(hi,3)} mm pela folga de montagem. Conferir também as distâncias normativas e o acesso da ferramenta.")
        st.caption(f"Bloco centrado de referência · Bb ≥ {fmt(fit['block_min_x'],1)} mm, Nb ≥ {fmt(fit['block_min_y'],1)} mm, Ab ≥ {fmt(fit['depth_min'],1)} mm com o Nb informado. Para bloco excêntrico conferir cada face.")
        st.caption(f"Menor folga da arruela com o conjunto soldado de {fmt(fit['joint'],3)} mm. Valor negativo indica possível interferência com a folga mobilizada.")
    with results:
        st.warning(summary)
        st.image(image,width="stretch")
        st.table([{"Verificação":name,"Solicitação":fmt(sd,3),"Resistência":fmt(rd,3) if rd is not None else "—",
                   "Unidade":unit,"Índice":fmt(index,3) if index is not None else "Sem tração"} for name,sd,rd,unit,index in rows])
        st.caption(SCOPE)
        st.subheader("Pendências do detalhe")
        for issue in extra["issues"]:
            st.write("• "+issue)
        with st.expander("Faixas de placa, alavanca e soldas"):
            st.caption("Faixas elásticas alternativas com pressão máxima do respectivo painel.")
            st.table([{"Painel":j["name"],"Vão (mm)":fmt(j["span"]),"Pressão (MPa)":fmt(j["q"]),"Espessura por flexão (mm)":fmt(j["tp"])} for j in extra["panels"]])
            if extra["lever"]:
                st.caption("Alavanca elástica por faixa. A reação adicional Q é aplicada à haste e à ancoragem na análise complementar.")
                st.table([{"Haste":j["id"],"Eixo":j["axis"],"Largura (mm)":fmt(j["b"]),"T (kN)":fmt(j["tension"]/1000),"Q (kN)":fmt(j["Q"]/1000),"T + Q (kN)":fmt(j["B"]/1000)} for j in extra["lever"]])
            st.caption("Pernas em mm. Limites de borda sem reforço. Conferir execução e sequência de montagem.")
            st.table([{"Filete":j["name"],"Mín.":fmt(j["lo"]),"Máx.":fmt(j["hi"]),"Informada":fmt(j["nom"]),"Usada":fmt(j["used"])} for j in extra["legs"]])
        st.download_button("Baixar desenho cotado",image,"Base_W_desenho.png","image/png",key="baw_png",on_click="ignore")
    with reports:
        st.warning(summary)
        st.download_button("Salvar combinação em JSON", dump_case(c), "Base_W_duas_laterais.json", "application/json", key="baw_json", on_click="ignore")
        st.caption("Os arquivos usam os esforços, a geometria e as hipóteses desta combinação.")
        exports=_reports(c)
        for i,(label,slug) in enumerate([("Simplificada","simplificada"),("Completa","completa")]):
            st.subheader("Memória "+label.lower())
            st.caption("Duas tabelas e o desenho cotado." if i==0 else "Equilíbrio e hipóteses, faixas de placa, alavanca, seções chanfradas, soldas, pilar e ancoragem.")
            left,right=st.columns(2)
            for container,bts,ext,mime in zip((left,right),exports[i],("docx","pdf"),("application/vnd.openxmlformats-officedocument.wordprocessingml.document","application/pdf")):
                container.download_button("Baixar "+label.lower()+" · "+ext.upper(),bts,"Base_W_MC_"+slug+"."+ext,mime,key="baw_"+slug+ext,on_click="ignore")
