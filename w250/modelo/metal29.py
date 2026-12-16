"""Resistência local do W e da chapa por solução convergida, em MPa e mm.

Recebe o dicionário completo após soldas.incorporar. O acervo guarda os
extremos por faixa e as forças lineares nas estações dos filetes. São dois
controles independentes. Hipóteses e limites em docs/METAL_W250_R29.md.
"""
from dataclasses import asdict
from math import hypot, isclose, isfinite, sqrt

if __package__:
    from .metal_base import CHAPA, PERFIL, resistencias
else:  # Execução direta de execucao.py no processo do MEF.
    from metal_base import CHAPA, PERFIL, resistencias


_ACOS = {"Perfil": PERFIL, "Chapa": CHAPA}
# Área unitária íntegra, sem furos. Verificar Ct fora desse domínio.
_RD = {nome: resistencias(aco, 1., 1., 1., 1.) for nome, aco in _ACOS.items()}
_W = {"ExtS": 13., "ExtN": 13., "Alma": 7.6}
_ALMA = {"AlmaD", "AlmaE"}
_MESAS = {"ExtS", "ExtN", "IntSE", "IntSD", "IntNE", "IntND"}


def _checar(ok):
    if not ok:
        raise ValueError("Conferir geometria, materiais e estações do metal-base do W 250.")


def _indice(parte, secao, controle, sigma, tau, **posicao):
    """σ em módulo. A referência à compressão fica limitada ao escoamento local."""
    _checar(isfinite(sigma) and isfinite(tau) and tau >= 0.)
    r = _RD[parte]
    un, uv = abs(sigma)/r["NtRd"], tau/r["VRd"]
    # Tensão equivalente reduzida a uma normal e duas tangenciais do corte.
    # No acervo, fy/γa1 < fu/γa2 e o termo VM já envolve hypot(un, uv).
    vm = hypot(sigma, sqrt(3)*tau)/r["Ny"]
    return dict(parte=parte, secao=secao, controle=controle,
                sigma_MPa=abs(sigma), tau_MPa=tau, fn_MPa=r["NtRd"], fv_MPa=r["VRd"],
                Un=un, Uv=uv, Uvm=vm, U=max(un, uv, vm), **posicao)


def _faixas(m):
    for parte, chave, nomes in (("Perfil", "locais_W", set(_W)),
                                ("Chapa", "faixas_chapa", _MESAS | _ALMA)):
        grupo = m[chave]
        _checar(len(grupo) == len(nomes) and {s["secao"] for s in grupo} == nomes)
        for s in grupo:
            if parte == "Perfil":
                _checar(s["espessura_mm"] == _W[s["secao"]])
            # O MEF já linearizou σ pela espessura e integrou as duas
            # tangenciais. Não se conhece τ no mesmo ponto de σ máximo.
            sigma = s["sigma_extrema_critica_MPa"]
            tau = s["U_tau_local_ref"]*_RD[parte]["VRd"]
            linha = _indice(parte, s["secao"], "Faixa", sigma, tau,
                            s_normal_mm=s["s_critico_mm"], s_corte_mm=s["s_tau_critico_mm"])
            _checar(isclose(linha["Un"], s["U_sigma_local_ref"], abs_tol=1.e-10))
            yield linha


def _filetes(obj, nomes):
    """Usa planos através da espessura das peças, nunca a perna como espessura."""
    t = obj["resumo"]["t"]
    pontos = {nome: [] for nome in nomes}
    for p in obj["estacoes"]:
        _checar(p["cordao"] in pontos)
        pontos[p["cordao"]].append(p)
    # As faces opostas do modelo compartilham a malha na direção do cordão.
    # Conservar também o controle de cada face, inclusive na terminação de
    # um cordão interno, onde só parte da estação externa tem par.
    pares = {}
    for nome, estacoes in pontos.items():
        _checar(len(estacoes) >= 2)
        alma = nome in _ALMA
        regiao = "Alma" if alma else "Ext" + nome[3]
        esp = _W[regiao]
        lado = nome if alma else nome[:3]
        if alma:
            inicio, fixo = -109., (3.8 if nome == "AlmaD" else -3.8)
        else:
            inicio = 14.8 if nome.endswith("D") else -74. + obj["resumo"]["recuo"]
            fixo = (133. if lado == "Ext" else 120.) * (1 if regiao == "ExtN" else -1)
        da_chapa, do_perfil = [], []
        for p in estacoes:
            x, y = p["x"], p["y"]
            coord, transversal = (y, x) if alma else (x, y)
            _checar(abs(coord - inicio - p["s"]) < 1.e-7 and abs(transversal - fixo) < 1.e-7
                    and isfinite(p["Ltrib"]) and p["Ltrib"] > 0.)
            faces = pares.setdefault((regiao, round(coord, 8)), {})
            _checar(lado not in faces)
            faces[lado] = (p["qx"], p["qy"], p["qz"])
            # Corte da chapa com normal X para a alma e Y para as mesas.
            qn, ql = (p["qx"], p["qy"]) if alma else (p["qy"], p["qx"])
            da_chapa.append(_indice("Chapa", nome, "Filete", 1000*qn/t,
                                    1000*hypot(ql, p["qz"])/t, s_mm=p["s"]))
            do_perfil.append(_indice("Perfil", nome, "Filete", 1000*p["qz"]/esp,
                                     1000*hypot(p["qx"], p["qy"])/esp, s_mm=p["s"]))
        for grupo in (da_chapa, do_perfil):
            yield max(grupo, key=lambda a: a["U"])

    criticos = {}
    for (regiao, coord), faces in pares.items():
        alma = regiao == "Alma"
        if not alma and abs(coord) < 14.8:
            _checar(set(faces) == {"Ext"})
            continue
        _checar(set(faces) == (_ALMA if alma else {"Ext", "Int"}))
        qx, qy, qz = (sum(v) for v in zip(*faces.values()))
        esp = _W[regiao]
        linha = _indice("Perfil", regiao, "Duas faces", 1000*qz/esp, 1000*hypot(qx, qy)/esp,
                        eixo="y" if alma else "x", coordenada_mm=coord)
        if regiao not in criticos or linha["U"] > criticos[regiao]["U"]:
            criticos[regiao] = linha
    yield from criticos.values()


def _penetracao(pt):
    for trecho in pt["partes"]:
        _checar(bool(trecho["estacoes"]))
        for parte in _ACOS:
            yield max((_indice(parte, trecho["nome"], "PT", p["sigma_MPa"], p["tau_MPa"],
                               x_mm=p["x_mm"], y_mm=p["y_mm"]) for p in trecho["estacoes"]),
                      key=lambda a: a["U"])


def calcular(obj):
    """Envoltória local de um único apoio. Sem atualização do objeto de origem."""
    r, m = obj["resumo"], obj["metal"]
    modo = r.get("solda", "filetes")  # R11 e R19 têm apenas filetes.
    _checar(not r["ct"] and abs(r["Cw"]) <= 1.e-9 and m["t_mm"] == r["t"] > 0 and isfinite(r["t"])
            and m["perna_mesas_mm"] == r["d"] and m["perfil"] == asdict(PERFIL)
            and m["chapa"] == asdict(CHAPA))
    _checar(modo in ("filetes", "mista", "total"))
    nomes = _MESAS | _ALMA if modo == "filetes" else (_ALMA if modo == "mista" else set())
    _checar({x["cordao"] for x in obj["cordoes"]} == nomes and len(obj["estacoes"]) == r["n_est"])
    _checar(bool(obj.get("penetracao")) == (modo != "filetes"))
    faixas = list(_faixas(m))
    interfaces = list(_filetes(obj, sorted(nomes)))
    if modo != "filetes":
        partes = {"Mesa S", "Mesa N"} | ({"Alma"} if modo == "total" else set())
        _checar({v["nome"] for v in obj["penetracao"]["partes"]} == partes)
        interfaces.extend(_penetracao(obj["penetracao"]))
    linhas = sorted(faixas + interfaces, key=lambda a: a["U"], reverse=True)
    return dict(U=linhas[0]["U"], critico=linhas[0], linhas=linhas,
                Uperfil=max(a["U"] for a in linhas if a["parte"] == "Perfil"),
                Uchapa=max(a["U"] for a in linhas if a["parte"] == "Chapa"),
                Ufaixas=max(a["U"] for a in faixas), Uinterface=max(a["U"] for a in interfaces),
                automatico=False)
