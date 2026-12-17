"""Entradas e leitura gráfica da base W. Nenhuma medida altera o MEF já resolvido."""
import math
import streamlit as st
from lro.base_medidas import ajudas, a11, avisos_estudo, conferencia_solda, linhas, notas, minimos_bloco
from .modelo.ancoragem import cenarios
from .modelo.geometria import geometria
from .modelo.tracao import conferir_altura
from .dados import ler, _indice, novos, novos_apoio
from . import mapa_mef, mapa_solda
from .vistas import fmt
from .figuras import gerar


def lembrar(chave,opcoes,padrao=0):
    valor=st.session_state.get("ultimo_"+chave)
    return opcoes.index(valor) if valor in opcoes else padrao


def guardar(*chaves):
    for chave in chaves:
        st.session_state["ultimo_"+chave]=st.session_state[chave]


def concreto():
    st.sidebar.markdown("#### Projeto e fuste")
    projeto=st.sidebar.text_input("Identificação do projeto",max_chars=120,key="w250_titulo")
    opcoes = {**cenarios, "Estudo • 800 × 950 mm": (800,950,0,0),
              "Estudo • 850 × 1.000 mm": (850,1000,0,0),
              "Estudo • 750 × 900 mm": (750,900,0,0)}
    ch=st.sidebar.expander("Exemplos de fuste").selectbox("Cenário de partida", list(opcoes),key="w250_cenario",
         help="Exemplos de geometria editáveis. Cada cenário mantém seus ajustes durante a sessão.")
    bx,by,ex,ey=opcoes[ch]
    p={}
    guardados=st.session_state.setdefault("w250_fustes",{})
    def campo(c,label,padrao,step=10.,prefixo=""):
        k=prefixo+c
        x=st.sidebar.number_input(label,value=float(guardados.get(k,padrao)),step=step,key="w250_"+k)
        guardados[k]=p[c]=x
    for key,label,x in [("bx","Dimensão X (mm)",bx),("by","Dimensão Y (mm)",by),
                        ("h","Altura disponível (mm)",900)]:
        campo(key,label,x,prefixo=ch)
    central=st.sidebar.checkbox("Placa centrada no fuste", value=guardados.get(ch+"central",not (ex or ey)),
        key="w250_centrada_"+ch,help="Desmarque para indicar a posição do centro da placa em relação ao centro do fuste.")
    guardados[ch+"central"]=central
    if central:p.update(ex=0.,ey=0.)
    else:
        campo("ex","Deslocamento em X (mm)",ex,prefixo=ch)
        campo("ey","Deslocamento em Y (mm)",ey,prefixo=ch)
        st.sidebar.caption("Valores positivos deslocam a placa para +X ou +Y em relação ao centro do fuste.")
    st.sidebar.markdown("#### Concreto e graute")
    campo("fck","fck (MPa)",25,5.)
    if st.sidebar.checkbox("Adotar f′c = fck para o estudo",guardados.get("igual",True),key="w250_igual",
        help="Hipótese numérica editável. Confira a especificação do material para o ACI."):
        p["fc_aci"]=p["fck"]
    else:campo("fc_aci","f′c para ACI (MPa)",p["fck"],5.)
    if st.sidebar.checkbox("Adotar graute com resistência de 2 fck",guardados.get("duplo",True),key="w250_duplo",
        help="Substitua pelo valor especificado para o graute expansivo se for diferente."):
        p["graute"]=2*p["fck"]
    else:campo("graute","Resistência do graute (MPa)",2*p["fck"],5.)
    st.sidebar.caption(f"ACI f′c = {fmt(p['fc_aci'])} MPa  ·  Graute = {fmt(p['graute'])} MPa. "
                       f"Mínimo recomendado de {fmt(2*p['fck'])} MPa. Confirmar os materiais.")
    return p,projeto


def casos_disponiveis(ids):
    campos=mapa_mef.disponiveis().union(novos(),novos_apoio(),st.session_state.get('w250_mapas',{}))
    so=st.checkbox("Apenas casos com mapa da chapa já calculado", value=st.session_state.get("ultimo_w250_com_mapa",False),key="w250_com_mapa",
                   help="Os demais têm reações, soldas e pontos de controle. A malha completa pode ser recalculada.")
    op=[k for k in ids if not so or k in campos]
    if not op:
        st.info("Nenhum campo disponível. Desmarque o filtro para ver os casos.")
        st.stop()
    return op


def descrever(caso,disponiveis):
    r=_indice()[caso]
    valores=[]
    for k in ('N','Mx','My','Vx','Vy'):
        x=r[k]
        if abs(x)<1e-7:continue
        valores.append((('Compressão ' if x>0 else 'Tração ')+fmt(abs(x))) if k=='N' else k+' '+fmt(x))
    modo=r.get('solda','filetes')
    mesas='PT' if modo!='filetes' else fmt(r['d'])
    alma='PT' if modo=='total' else fmt(r.get('alma',6))
    detalhe="PT integral" if modo=="total" else f"mesas/alma {mesas}/{alma} mm"
    tag="   ·   mapa" if caso in disponiveis or caso in novos() or caso in novos_apoio() or caso in st.session_state.get('w250_mapas',{}) else ""
    from .sensibilidade import disponiveis as apoio_disponivel
    if caso in apoio_disponivel():tag+="   ·   4 rigidezes"
    return caso+'  ·  '+'  ·  '.join(valores)+f"  |  {fmt(r['t'])} mm  ·  {detalhe}  ·  {r['malha']}{tag}"


def trocar_combinacao():
    estado = st.session_state
    origem = estado["w250_origem_json"]
    chave = estado["w250_combinacao_json"]
    vetor = origem["combinacoes"][chave]
    origem.update(combinacao=chave, Mz_kNm=vetor[5])
    estado["w250_acoes_editadas"]["Livre"] = vetor[:5]
    for k in ("N", "Mx", "My", "Vx", "Vy"):
        estado.pop("w250_Livre"+k, None)
    for k in list(estado):
        if k.startswith(("w250_conf_", "w250_doc_")) or k in ("w250_calculado", "w250_apoio", "w250_figuras"):
            del estado[k]


def acoes_livres():
    presets={"B":(-100.,15/2**.5,15/2**.5,12.,-16.),"T1":(-160.,0.,0.,0.,0.),
             "C1":(600.,0.,0.,0.,0.),"Mx":(0.,15.,0.,0.,0.),"My":(0.,0.,15.,0.,0.),"Livre":(0.,)*5}
    exemplos=st.sidebar.expander("Exemplos de esforços")
    nome=exemplos.radio("Valores de partida",list(presets),horizontal=True,key="w250_presets",index=lembrar("w250_presets",list(presets),5),
        help="B combina as cinco ações. T1 e C1 iniciam em tração e compressão. Mx e My iniciam em flexão pura. Livre começa zerado.")
    st.markdown("#### Esforços de cálculo no plano médio da placa")
    st.caption("N positivo comprime e negativo traciona. Mx atua em torno de X, paralelo às mesas. My atua em torno de Y, paralelo à alma. "
               "Momentos físicos (−Mx, −My, 0).")
    if nome!="Livre":
        st.info(f"Exemplo {nome} em edição. Volte a Livre em Exemplos de esforços para recuperar a sua combinação.")
    origem = st.session_state.get("w250_origem_json", {}) if nome == "Livre" else {}
    if origem.get("combinacoes"):
        chaves = list(origem["combinacoes"])
        st.selectbox("Combinação do arquivo", chaves, index=chaves.index(origem["combinacao"]),
                     key="w250_combinacao_json", on_change=trocar_combinacao,
                     help="Trocar a combinação repõe as cinco ações simultâneas e mantém o detalhe. A torção é apenas informativa.")
    memoria=st.session_state.setdefault("w250_acoes_editadas",{})
    def restaurar(op):
        st.session_state["w250_acoes_editadas"].pop(op,None)
        for k,x in zip(("N","Mx","My","Vx","Vy"),presets[op]):
            st.session_state["w250_"+op+k]=x
    if origem.get("combinacoes"):
        st.button("Restaurar ações da combinação", key="w250_restaurar_serie", on_click=trocar_combinacao)
    else:
        exemplos.button("Restaurar ações de partida",key="w250_restaurar",on_click=restaurar,args=(nome,))
    acoes=[col.number_input(k+(" (kN·m)" if k.startswith("M") else " (kN)"),
                value=float(y),format="%.6f" if nome=="B" or origem.get("combinacoes") else "%.3f",key="w250_"+nome+k)
           for k,col,y in zip(("N","Mx","My","Vx","Vy"),st.columns(5),memoria.get(nome,presets[nome]))]
    memoria[nome]=acoes
    return nome,acoes


def medidas_previas(tipo,t,d,hef,curta,p,alma=6,solda="filetes",recuo=0.,perfil=None):
    # Parâmetros geométricos iguais aos de junta.detalhes e solidos.coordenadas.
    db,df,lado,ta,g={"D32":(31.75,50.,75.,9.5,60.),"D38":(38.1,50.,75.,12.5,60.),
                     "D44":(44.45,60.,100.,12.5,70.)}[tipo]
    geo=geometria(perfil,tipo)
    x,y=geo.ax,geo.ay
    r=dict(tipo=tipo,t=t,d=d,alma=alma,solda=solda,recuo=recuo,
           diametro=db,furo=df,arruela=lado,ta=ta,graute=g,hef=hef)
    if perfil is not None:
        r["perfil"]=perfil
    v=a11(dict(resumo=r,hastes=[dict(x_mm=x,y_mm=y)]),dict(painel=p,graute_MPa=p['graute']))
    le=t+ta+g+(min(180,hef) if curta else hef)
    st.markdown(f"**Placa {fmt(v['b'])} × {fmt(v['l'])} × {fmt(t)} mm**  ·  Hastes Ø{fmt(db)} mm a {fmt(2*x)} × {fmt(2*y)} mm  ·  "
        f"Furo Ø{fmt(df)} mm  ·  Arruela {fmt(lado)} × {fmt(lado)} × {fmt(ta)} mm")
    st.caption(f"O modelo ajusta a planta e a posição das hastes à seção e à bitola. Graute de {fmt(g)} mm, comprimento elástico da haste de {fmt(le)} mm. "
               "O embutimento vai do topo do concreto ao apoio da porca enterrada. Exclui graute e placa.")
    h=ajudas(v)
    mesa=f"Mesas · filete de {fmt(d)} mm" if solda=="filetes" else "Mesas"
    txt_alma=f"Alma · filete de {fmt(alma)} mm" if solda!="total" else "Alma"
    st.caption(f"**{mesa}**  {h['leg_f']}  \n**{txt_alma}**  {h['leg_w']}")
    medidas,alertas=conferencia_solda(v)
    st.caption(medidas)
    for aviso in alertas:st.warning(aviso)
    bx,by=v["b"]+2*(g+abs(p["ex"])),v["l"]+2*(g+abs(p["ey"]))
    st.caption(f"**Sugestão geométrica**  ·  Para conter o graute a 45° com estes deslocamentos, reserve ao menos "
               f"{fmt(bx)} × {fmt(by)} mm em planta. Verifique também as bordas e a ancoragem.")
    with st.expander("Comparar o detalhe antes do cálculo"):
        st.write(notas(v)[0])
        for tx in avisos_estudo(v):st.write(tx)
        limites=minimos_bloco(v)
        st.write("Referências A36 para X, Y e altura do fuste em mm  ·  "+" × ".join(fmt(x) for x in limites))
        st.caption(h["hef"]+" "+h["h_grout"])
    return r,v


def validar(args,p,v):
    if args.get("solda", "filetes") != "filetes":
        esp = max(v["tw"], v["tf"]) if args["solda"] == "total" else v["tf"]
        if args["t"] < esp:
            return (f"Neste modelo a penetração total requer placa de pelo menos {fmt(esp)} mm "
                    "para cobrir a espessura da parte ligada. Ajuste a placa ou a soldagem.")
    if not all(math.isfinite(x) for x in args['acoes']) or not any(args['acoes']):
        return "Informe pelo menos uma ação diferente de zero. Use valores finitos."
    try:
        conferir_altura(p["h"],args["hef"],v["diametro"])
    except ValueError as exc:
        return str(exc)
    if min(v[k] for k in ["m_xm","m_xp","m_ym","m_yp"])<0:
        return "A placa ultrapassa o fuste. Confira dimensões e deslocamentos antes de calcular."
    if not all(20<=p[k]<=60 for k in ("fck","fc_aci")) or p["graute"]<=0:
        return "Use valores de fck e f′c de 20 a 60 MPa e resistência positiva para o graute."
    return None


def campo_campanha(obj,mef):
    r=obj['resumo']
    k=r['id']
    if r.get("k_N_mm3") is not None:
        return obj
    salvos=st.session_state.setdefault('w250_mapas',{})
    if k in salvos:
        candidato=dict(obj,campos=salvos[k])
        if mapa_mef.obter(candidato) is not None:return candidato
    if mapa_mef.obter(obj) is None:
        st.caption("Este resultado conserva as reações e os máximos da chapa. Para incluir o mapa por elemento na tela e no Word, recalcule o campo.")
        if st.button("Calcular mapa completo do MEF",key="w250_novo_mapa"):
            try:
                with st.spinner("Resolvendo novamente e conferindo o campo com o caso salvo…"):
                    novo=mef(mapa_mef.entrada(obj),forcar=True)
                candidato=dict(obj,campos=novo['campos'])
                if mapa_mef.obter(candidato) is None:
                    raise ValueError("O campo não reproduziu a malha ou o pico salvo. Mantidos somente os dados originais.")
                salvos[k]=novo['campos']
                return candidato
            except (KeyError,ValueError,ArithmeticError) as exc:
                st.error(f"Campo indisponível. {exc}")
    return obj


def imagens(obj,anc):
    # Cache limitado ao último caso da sessão, sem dados de outros usuários.
    r=obj['resumo']
    k=(obj.get("r29",{}).get("soldada"),obj.get("r29",{}).get("perna"),tuple(mapa_mef.assinatura(obj)), r['id'], r['VM'], r.get('solda','filetes'), r['d'], r.get('alma',6),
       tuple(anc['painel'][s] for s in ('bx','by','h','ex','ey','fc_aci','fck')),
       bool(obj.get('campos')), tuple((p.name, p.stat().st_mtime_ns) for p in mapa_mef.arquivos() if p.is_file()))
    salva=st.session_state.get('w250_figuras')
    if salva is None or salva[0]!=k:
        salva=(k,gerar(obj,anc))
        st.session_state['w250_figuras']=salva
    return salva[1]


def desenhos(figs,obj):
    modo=obj['resumo'].get('solda','filetes')
    legenda={
        "filetes":"A planta indica os máximos locais dos oito filetes. A curva compara Uq por comprimento e Uloc na garganta.",
        "mista":"A planta reúne dois filetes na alma e penetração total nas mesas. Confira Uq e Uloc nos filetes.",
        "total":"A planta indica os máximos da triagem por penetração total nas mesas e na alma.",
    }[modo]
    if modo!="filetes":
        legenda+=(" Na penetração total, o índice de referência combina tensões no mesmo ponto da distribuição "
                  "afim de cada parte. Confira também o pico local do MEF em separado.")
    grupos=[("Chapa · MEF","mef","O mapa de von Mises indica utilização. A abertura é o afastamento da face inferior em mm. Cada escala varia com o caso. A cor mais quente marca o maior valor e pode corresponder a índice inferior a 1."),
            ("Reações","reacoes","Vista superior. O círculo laranja indica um ponto de máximo da chapa. O losango indica o centro da compressão, quando há contato."),
            ("Cones","cone","As cores indicam quantas projeções cobrem cada ponto. O cálculo conta a área comum uma vez e exclui a hachura externa ao fuste. A projeção quadrada representa a área de cálculo."),
            ("Cone crítico","subgrupo","Projeção crítica, incluindo a triagem de transição quando aplicável. A área desta figura não se soma à do grupo principal."),
            ("Soldas","solda",legenda+" Escolha outro trecho na verificação de soldas."),
            ("Geometria","geometria","Planta em milímetros. Perspectiva ilustrativa com o perfil interrompido. Porcas esquemáticas.")]
    grupos=[(a,k,s) for a,k,s in grupos if figs[k]]
    tabs=st.tabs([a for a,k,s in grupos])
    for tab,(a,k,s) in zip(tabs,grupos):
        with tab:
            st.image(figs[k],width="stretch")
            st.caption(s)


def quadro(medidas,recomendacoes,v):
    with st.expander("Medidas adotadas, limites e recomendações • Tabela 18"):
        st.write(recomendacoes[0])
        for s in avisos_estudo(v):st.write(s)
        st.caption(recomendacoes[1]+" O traço indica dado ausente ou limite sem indicação no quadro.")
        # A lista de leitura ocupa uma coluna em telas estreitas.
        if st.toggle("Ler em lista",key="w250_lista",help="Exibe as cinco informações em cada item, inclusive no celular."):
            for nome,valor,mi,ma,ref in medidas:
                st.markdown(f"**{nome}**  ·  Adotado {valor}  \nMín. {mi}  ·  Máx. {ma}  ·  Ref. {ref}")
        else:
            st.dataframe([dict(zip(("Medida","Adotado","Mínimo","Máximo","Referência"),row)) for row in medidas],
                         hide_index=True,width="stretch",height=400)
        for tx in recomendacoes[2:]:st.write(tx)
