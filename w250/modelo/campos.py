"""Campos para planta da chapa. Valores por quadrilátero real, sem alisamento."""
import numpy as np


def extrair(q, out, vm_por_elemento):
    """No plano XY, cada quadrilátero representa os seis hexaedros empilhados.

    VM é o máximo das quatro linhas de Gauss nas duas fibras linearizadas.
    Abertura é o máximo deslocamento vertical entre os quatro nós inferiores.
    A geometria é a inicial, inclusive os contornos poligonais dos furos.
    """
    vm = np.concatenate(vm_por_elemento)
    uz = out["U"][:q.nn, 2]
    if min(uz) < -1.e-10 or vm.shape != (q.nc,):
        raise ValueError("Campos de placa incompatíveis com o apoio ou a malha.")
    if not (np.isfinite(vm).all() and np.isfinite(uz).all()):
        raise ValueError("Resultados não finitos na placa.")
    return dict(xy_mm=q.xy.tolist(), elementos=q.c.tolist(), camadas=q.n,
                vm=vm.tolist(), uz_mm=np.maximum(uz, 0.).tolist())


def entrada(obj):
    """Recupera a entrada mecânica do caso, retirando ruído do equilíbrio global."""
    r = obj["resumo"]
    if r["ct"]:
        raise ValueError("O mapa desta revisão pressupõe transferência integral pelas soldas.")
    acoes = [round(float(r[k]), 12) for k in ("N", "Mx", "My", "Vx", "Vy")]
    acoes = [0. if abs(x) < 1.e-9 else x for x in acoes]
    return dict(acoes=acoes, i={"H": 8, "I": 9, "J": 10, "M": 13}[r["malha"]],
                **{k: r[k] for k in ("t", "d", "tipo", "hef", "escala", "curta")})


def assinatura(obj):
    """Identifica a solução mecânica. Alterar o fuste não refaz o MEF."""
    r = obj["resumo"]
    return ["R20-1", r["tipo"], r["malha"], bool(r["ct"]), bool(r["curta"])] + [
        round(float(r[k]), 9) for k in ("N", "Mx", "My", "Vx", "Vy", "t", "d", "hef",
                                        "escala", "recuo", "Le", "furo", "graute")
    ]
