"""Separar hipótese de montagem, domínio de estudo e excessos numéricos.

A declaração do projeto não altera forças, resistências ou a abrangência da
validação. A cada mudança de fuste a série é reavaliada antes da emissão.
"""
from math import isfinite
from ..secoes import AVISO
from . import grupos31, pressao31, conferencia31
from .ancoragem import conferir_fuste, dados_fuste


def aviso_detalhe(args):
    """As novas medidas não herdam a classificação dos ensaios arquivados."""
    modo = args.get("solda", "filetes")
    if (args["t"] not in (19,22,25,32,38,44.5,50,63) or
            args["tipo"] not in ("D32","D38","D44") or
            (modo == "filetes" and args["d"] not in (6,8,9,10,11,12)) or
            (modo != "total" and args.get("alma", 6) not in (6,7,8))):
        return ("Detalhe fora da campanha de referência. Verifique a chapa, os filetes e a "
                "ancoragem de forma independente antes de usar em projeto.")
    return None


def registrar(obj, anc, fator):
    """Aplicar no mesmo apoio, depois de conferir o campo e o equilíbrio."""
    d = obj["r29"]
    arruelas = d["arruelas"] + [a for c in anc["r30"]["cenarios"] for a in c["arruelas"]]
    return dict(fator=fator, pressao=pressao31.verificar(obj, anc["apoio"]["limite_MPa"]),
                grupo=grupos31.verificar(obj, anc), pendencias=anc["painel"]["pendencias"],
                Ugrupo=d["Ugrupo"], Udetalhe=max(a["Udetalhe"] for a in arruelas),
                Usolda=max(a["Usolda"] for a in arruelas))


def _serie(obj, anc):
    estudo = obj.get("estudo_apoio")
    if estudo is None:
        if obj["resumo"].get("k_N_mm3") is not None:
            raise ValueError("Faltam os quatro apoios para a avaliação da série.")
        return [registrar(obj, anc, None)]
    controles = estudo.get("controles31", [])
    dados = {l["fator"]:l for l in estudo["linhas"] if l["fator"] is not None}
    if len(dados) != 4 or [c["fator"] for c in controles] != [.5, 1., 2., 4.]:
        raise ValueError("Reintegre os quatro apoios antes de emitir a R31.")
    for c in controles:
        g, p = c["grupo"], c["pressao"]
        l = dados[c["fator"]]
        if (g["fuste"] != dados_fuste(anc) or l["k"] != g["k_N_mm3"] or
                p["k_N_mm3"] != l["k"] or l["Uanc"] != g["U_final"] or
                p["limite_MPa"] != anc["apoio"]["limite_MPa"] or
                p["pico_MPa"] != l["pico"] or p["Upico"] != l["Upico"] or
                (c["fator"] == 1 and g != grupos31.verificar(obj, anc))):
            raise ValueError("Dados de pressão ou ancoragem incompatíveis com o apoio.")
    return controles


def avaliar(obj, anc, *, montagem=False, documento=""):
    """O detalhe soldado só admite declaração identificada e ainda condicional."""
    conferir_fuste(obj, anc)
    if type(montagem) is not bool or not isinstance(documento, str) or len(documento) > 70:
        raise ValueError("Identifique o detalhe de montagem em até 70 caracteres.")
    r, d, a = obj["resumo"], obj["r29"], anc["r30"]
    estudo = obj.get("estudo_apoio")
    linhas = _serie(obj, anc)
    grupos = grupos31.envolver(dict(fator=l["fator"], **l["grupo"]) for l in linhas)
    pressoes = [dict(fator=l["fator"], **l["pressao"]) for l in linhas]
    pior = max(pressoes, key=lambda p:p["Upico"] or 0.)
    if estudo:
        maximos = {k:v["maximo"] for k,v in estudo["envoltoria"].items()}
        if maximos["Uanc"] != grupos["U_final"]:
            raise ValueError("A interação da série não corresponde à ancoragem.")
    else:
        s = obj["soldas"]
        maximos = dict(Uanc=grupos["U_final"], VM=r["VM"], Umetal=d["Umetal"],
                       Uq=s["Uq"], Uloc=s["Uloc"], UPT=s["UPT"])
    maximos.update({k:l["maximo"] for k,l in a["envoltoria"].items()})
    maximos["Upico"] = pior["Upico"]
    for chave in ("Ugrupo", "Udetalhe", "Usolda"):
        maximos[chave] = max((l[chave] for l in linhas if l[chave] is not None), default=None)
    if any(not isfinite(u) or u < 0 for u in maximos.values() if u is not None):
        raise ValueError("Índice de controle inválido. Reveja a solução.")
    excedidos = [k for k,u in maximos.items() if u is not None and u > 1.]
    pendencias = list(dict.fromkeys(t for l in linhas for t in l["pendencias"]))
    adicional = r.get("perfil") is not None
    aviso = aviso_detalhe(r)
    if aviso:
        pendencias.insert(0, aviso)
    if adicional:
        pendencias.insert(0, AVISO)
    if adicional or aviso:
        if any(c["compr_mm"] + 1e-7 < max(40., 4*c["perna"]) for c in obj["cordoes"]):
            pendencias.append("Há filetes curtos. Rever os comprimentos efetivos antes de usar a perna integral.")
    limite = anc["apoio"]["limite_MPa"]
    if d["fck"] > 50:
        pendencias.append("fck superior a 50 MPa, fora do domínio da referência brasileira de apoio.")
    if not estudo:
        pendencias.append("Recalcular o apoio deformável com as quatro rigidezes.")
    elif pior["Upico"] > 1:
        pendencias.append("Pico local acima da referência. Rever o contato sem substituir o pico pela média.")
    if estudo and estudo["divergencias"]:
        pendencias.append("Justificar o apoio. A comparação com o rígido altera o atendimento em " +
                          ", ".join(estudo["divergencias"]) + ".")
    pt = r.get("solda", "filetes") != "filetes"
    if pt:
        pendencias.append("Penetração total em estudo, inclusive na junta mista.")
    condicao = a["condicao"]
    doc = " ".join(documento.split()) if condicao == "montagem" else ""
    declarada = bool(montagem and doc)
    corte = condicao
    if condicao == "montagem":
        if not declarada:
            pendencias.append("Falta identificar e confirmar o detalhe de montagem das quatro arruelas.")
        chaves = ("Uel","Utransf","Uarruela","Ugrupo","Udetalhe","Usolda")
        corte = ("rever" if any(k in excedidos for k in chaves) else
                 "condicional" if declarada else "pendente")
    if condicao == "historico":
        pendencias.append("Editar uma cópia e resolver o MEF com o caminho de corte escolhido.")
    if condicao == "triagem":
        pendencias.append("Demonstrar a transferência após a folga ou rever o dispositivo de corte.")
    if grupos["muda_subconjunto"] or grupos["muda_transicao"] or grupos["muda_rigidez"] or grupos["muda_mascara"]:
        pendencias.append("A decisão da ancoragem depende da hipótese. Manter a envoltória e revisar o grupo crítico.")
    if d["fck"] > 50:
        escopo = "fora"
    elif adicional:
        escopo = "secao"
    elif aviso:
        escopo = "detalhe"
    elif pt:
        escopo = "experimental"
    elif not estudo or condicao == "historico":
        escopo = "referencia"
    elif condicao == "triagem":
        escopo = "triagem"
    elif condicao == "montagem":
        escopo = "rever" if corte == "rever" else corte
    else:
        escopo = "sem_corte"
    codigo = conferencia31.chave(a["identificacao"], dados_fuste(anc))
    cobertura = conferencia31.comparar(codigo, maximos) if estudo and not adicional and not aviso else "externa"
    if cobertura in ("diverge", "indisponivel"):
        pendencias.append("Não foi possível reproduzir a referência. Conferir os dados da campanha R31.")
    return dict(chave=codigo, cobertura=cobertura, escopo=escopo, transferencia=corte, condicao=condicao, declarada=declarada,
                documento=doc if declarada else "", limite_MPa=limite, pressao=pressoes,
                fator_pico=pior["fator"], grupos=grupos, maximos=maximos, excessos=excedidos,
                pendencias=pendencias, penetracao=pt, rigido=not estudo, automatico=False,
                referencia=anc["r30"]["identificacao"], fuste=dados_fuste(anc),
                validacao_integral=False)
