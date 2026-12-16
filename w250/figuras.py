"""Figuras comuns à tela e às duas memórias do W 250."""
from . import mapa_cone, mapa_mef, mapa_solda, vistas


def gerar(obj,anc):
    p=anc['painel']
    g=p['grupo']
    return {
        'geometria':vistas.geometria(obj,anc),
        'reacoes':vistas.reacoes(obj,anc),
        'mef':mapa_mef.figura(obj,anc),
        'solda':mapa_solda.figura(obj,anc) if obj.get('redistribuicao') else None,
        'cone':mapa_cone.figura(obj,anc),
        'subgrupo':mapa_cone.figura(obj,anc,subgrupo=True)
          if g and p['critico'] and g['hastes']!=p['critico']['hastes'] else None,
    }
