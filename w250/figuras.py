"""Figuras comuns à tela e às duas memórias da base I/H."""
from . import mapa_cone, mapa_mef, mapa_solda, vistas
from .modelo.ancoragem import conferir_fuste


def gerar(obj,anc):
    conferir_fuste(obj, anc)
    p=anc['painel']
    g=p['grupo']
    return {
        'geometria':vistas.geometria(obj,anc),
        'reacoes':vistas.reacoes(obj,anc),
        'mef':mapa_mef.figura(obj,anc),
        'solda':mapa_solda.figura(obj,anc) if mapa_solda.selecoes(obj) else None,
        'cone':mapa_cone.figura(obj,anc),
        'subgrupo':mapa_cone.figura(obj,anc,subgrupo=True)
          if g and p['critico'] and g['hastes']!=p['critico']['hastes'] else None,
    }
