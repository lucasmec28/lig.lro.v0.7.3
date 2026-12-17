"""Prévia geométrica da base I/H, em mm. Não altera o modelo ou sua decisão.

A verificação das arruelas é feita sem esforço para consultar a geometria da
própria rotina de cálculo. A projeção do graute parte de cada face da chapa.
Os 50 mm de cobrimento são a referência de estudo em modelo.tracao.
"""
from math import isfinite

from .modelo import arruela29, tracao
from .modelo.geometria import geometria


def _mm(valor):
    return format(valor, ".4f").rstrip("0").rstrip(".").replace(".", ",") + " mm"


def _arruela(r, soldada, perna):
    try:
        a = arruela29.calcular(r, 0., 0., soldada=soldada,
                               perna=6. if perna is None else perna)
    except ValueError as exc:
        # A prévia é informativa. O cálculo preserva sua validação original.
        return [str(exc)]
    if not soldada:
        if a["deslocamento_mm"] >= a["afastamento_mm"]:
            return [f"A arruela solta pode tocar o perfil ou o filete da mesa. "
                    f"Na posição central há {_mm(a['afastamento_mm'])} livres e o deslocamento "
                    f"pode chegar a {_mm(a['deslocamento_mm'])}. Conferir a montagem e o recuo do filete."]
        return []
    w, minimo, maximo = a["perna_mm"], a["perna_min_mm"], a["perna_max_mm"]
    if w < minimo or w > maximo:
        texto = (f"Filete da arruela com perna de {_mm(w)}. "
                 f"Faixa do detalhe de {_mm(minimo)} a {_mm(maximo)}.")
        if w > a["margem_mm"]:
            texto += f" Há apenas {_mm(a['margem_mm'])} até a borda da placa."
        if w > maximo:
            texto += " Conferir espaço junto à mesa, acesso para soldagem e espessura da arruela."
        return [texto]
    return []


def avisos(r, p, soldada=False, perna=None):
    """Devolve avisos para as entradas ou o resultado, sem avaliar a resistência.

    Os deslocamentos ex e ey são do centro da placa em relação ao fuste.
    A espessura do graute vem de r. Em p, graute é uma resistência (MPa).
    """
    alertas = _arruela(r, soldada, perna)
    if r["tipo"] not in arruela29._SERIE:
        return alertas
    db = arruela29._SERIE[r["tipo"]][0]
    g = geometria(r.get("perfil"), r["tipo"])
    b, l, x, y = g.B, g.L, g.ax, g.ay
    if not all(isfinite(p[k]) for k in ("bx", "by", "h", "ex", "ey")):
        return alertas + ["Confira as dimensões e os deslocamentos do fuste."]
    mx, my = (p["bx"]-b)/2, (p["by"]-l)/2
    margens = {"+X": mx-p["ex"], "−X": mx+p["ex"], "+Y": my-p["ey"], "−Y": my+p["ey"]}
    fora = [f"{lado} ({_mm(-m)})" for lado, m in margens.items() if m < 0]
    if fora:
        alertas.append("A placa ultrapassa o fuste em " + ", ".join(fora) +
                       ". Rever a posição ou as dimensões do apoio.")
    else:
        g = r["graute"]
        falta = [f"{lado} ({_mm(g-m)})" for lado, m in margens.items() if m < g]
        if falta:
            alertas.append("A projeção do graute a 45° ultrapassa o fuste em " +
                           ", ".join(falta) + f". Reservar {_mm(g)} a partir de cada borda da placa.")
    # Mesmas porcas pesadas dos três detalhes do modelo. O raio aos vértices
    # governa sobre o raio circular equivalente em D32, D38 e D44.
    vertices, altura = tracao._PORCAS[round(db/tracao.IN, 8)]
    ponta = r["hef"] + altura*tracao.IN + tracao._PONTA
    cob = tracao._COB
    inferior = p["h"] - ponta
    if inferior < -1.e-9:
        alertas.append(f"A porca inferior e a ponta excedem o fuste em {_mm(-inferior)}. "
                       f"Para acomodá-las com o cobrimento de referência de {_mm(cob)}, "
                       f"a altura necessária é {_mm(ponta+cob)}.")
    elif inferior < cob - 1.e-9:
        alertas.append(f"Sob a ponta da haste restam {_mm(max(0., inferior))}. "
                       f"Para o cobrimento de referência de {_mm(cob)}, "
                       f"considerar altura de {_mm(ponta+cob)}.")
    if not fora:
        lateral = min(mx-abs(p["ex"])+b/2-x, my-abs(p["ey"])+l/2-y) - vertices*tracao.IN/2
        if lateral < cob - 1.e-9:
            alertas.append(f"Entre o vértice da porca enterrada e a face lateral do fuste "
                           f"restam {_mm(lateral)}. A referência do estudo é {_mm(cob)}. "
                           "Conferir o cobrimento de projeto.")
    return alertas


def transicoes(r,p,corte):
    """Alerta de proximidade em 5 mm, apenas para destaque na interface.

    Usa a mesma seleção geométrica do controle por fileira. O destaque não
    prescreve tolerância de montagem nem altera as hipóteses de cálculo.
    """
    from .modelo.fileira30 import _fileiras
    xy=list(geometria(r.get("perfil"), r["tipo"]).hastes)
    if not all(isfinite(v) for v in corte):
        return []
    avisos=[]
    for j,valor in enumerate(corte):
        if abs(valor)<1.e-10:
            continue
        try:
            nome,_,s,c=next(_fileiras(xy,(0.,valor) if j else (valor,0.),p))
        except ValueError:
            # A placa fora do fuste já tem diagnóstico específico.
            continue
        d=c-s
        if abs(d)>5.:
            continue
        if abs(d)<.00005:
            msg=("A posição está no limite de troca de fileira. "
                 f"A hipótese adotada é a de {nome.split('_')[0]}.")
        elif d>0:
            msg=f"Reduzir a distância à borda em {_mm(d)} muda a fileira da frente para a de fundo."
        else:
            msg=f"Aumentar a distância à borda em mais de {_mm(-d)} muda a fileira de fundo para a da frente."
        avisos.append(f"Corte em {nome[-1]}. Distância à borda de {_mm(c)} e espaçamento de {_mm(s)}. "
                      f"{msg} Se as tolerâncias alcançarem o limite, confira as posições extremas "
                      "e adote a mais desfavorável.")
    return avisos
