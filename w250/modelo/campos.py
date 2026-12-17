"""Campos para planta da chapa. Valores por quadrilátero real, sem alisamento."""
import numpy as np
if __package__:
    from .geometria import geometria
else:
    from geometria import geometria


def extrair(q, out, vm_por_elemento, k=None):
    """No plano XY, cada quadrilátero representa os seis hexaedros empilhados.

    VM é o máximo das quatro linhas de Gauss nas duas fibras linearizadas.
    Abertura é o máximo deslocamento vertical entre os quatro nós inferiores.
    A geometria é a inicial, inclusive os contornos poligonais dos furos.
    """
    vm = np.concatenate(vm_por_elemento)
    uz = out["U"][:q.nn, 2]
    if (k is None and min(uz) < -1.e-10) or vm.shape != (q.nc,):
        raise ValueError("Campos de placa incompatíveis com o apoio ou a malha.")
    if not (np.isfinite(vm).all() and np.isfinite(uz).all()):
        raise ValueError("Resultados não finitos na placa.")
    extra={}
    if k is not None:
        extra=dict(p_MPa=(out['P']/q.area0).tolist(), area_mm2=q.area0.tolist(), dz_mm=uz.tolist())
    return dict(**extra,xy_mm=q.xy.tolist(), elementos=q.c.tolist(), camadas=q.n,
                vm=vm.tolist(), uz_mm=np.maximum(uz, 0.).tolist())


def entrada(obj):
    """Recupera a entrada mecânica do caso, retirando ruído do equilíbrio global."""
    r = obj["resumo"]
    if r["ct"]:
        raise ValueError("O mapa desta revisão pressupõe transferência integral pelas soldas.")
    acoes = [round(float(r[k]), 12) for k in ("N", "Mx", "My", "Vx", "Vy")]
    acoes = [0. if abs(x) < 1.e-9 else x for x in acoes]
    extra = {}
    if r.get("solda","filetes") != "filetes" or r.get("alma",6) != 6:
        extra = dict(solda=r["solda"], alma=r["alma"])
    if r.get("caminho"):
        extra["caminho"]=r["caminho"]
    if r.get("perfil") is not None:
        extra["perfil"] = dict(r["perfil"])
    return dict(**extra, acoes=acoes, i={"H": 8, "I": 9, "J": 10, "M": 13}[r["malha"]],
                **{k: r[k] for k in ("t", "d", "tipo", "hef", "escala", "curta")})


def assinatura(obj):
    """Identifica a solução mecânica. O apoio deformável depende da geometria e do fck por meio de k."""
    r = obj["resumo"]
    # Os mapas históricos correspondem exclusivamente aos filetes com alma de 6 mm.
    modo, alma = r.get("solda", "filetes"), r.get("alma", 6)
    prefixo = ["R20-1"] if (modo, alma) == ("filetes", 6) else ["R25-1", modo, alma]
    if r.get("caminho"):
        prefixo=["R29",r["caminho"],r["z_corte_mm"]]+prefixo
    if r.get('k_N_mm3') is not None:
        prefixo=['R27-K', r['k_N_mm3']]+prefixo
    # Identificar também seções que compartilham a mesma chapa e as mesmas
    # posições de hastes. Conservar a assinatura dos arquivos históricos.
    if r.get("perfil") is not None:
        g = geometria(r["perfil"], r["tipo"])
        prefixo = ["IH-1", g.nome, g.d, g.bf, g.tw, g.tf, g.r, g.B, g.L, g.ax, g.ay] + prefixo
    return prefixo + [r["tipo"], r["malha"], bool(r["ct"]), bool(r["curta"])] + [
        round(float(r[k]), 9) for k in ("N", "Mx", "My", "Vx", "Vy", "t", "d", "hef",
                                        "escala", "recuo", "Le", "furo", "graute")
    ]
