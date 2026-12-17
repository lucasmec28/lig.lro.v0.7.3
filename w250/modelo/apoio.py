"""Controles necessários de equilíbrio para contato compressivo de pressão finita.

O teste global não substitui as verificações das regiões individuais de contato.
Unidades de entrada em kN, mm e MPa. Nunca se divide por distância nula.
"""
from math import isclose, isfinite, pi


def verificar(obj, B, L, referencia):
    v = obj["apoio"]
    r = obj["resumo"]
    C = v["C_kN"]
    A = v["area_ativa_mm2"]
    centro = v.get("centro_mm")
    area_liquida = B * L - pi * r["furo"]**2
    if r.get("perfil") is not None and not isclose(
            v.get("area_bruta_menos_furos_mm2", 0.), area_liquida, abs_tol=1.e-5):
        raise ValueError("A área de apoio calculada pelo MEF não corresponde à placa da seção.")
    if (not all(isfinite(x) for x in (C, A, B, L, referencia, area_liquida, r["C"]))
            or min(C, A) < 0. or min(B, L, referencia, area_liquida) <= 0.
            or abs(C - r["C"]) > 1.e-6 or A > area_liquida + 1.e-4):
        raise ValueError("Geometria ou reação de apoio inconsistente.")
    media = 1000*C/A if A else 0.
    dados = dict(media_MPa=media, limite_MPa=referencia, Umedia=media/referencia,
                 p_inferior_MPa=None, U_inferior=None, centro_mm=centro,
                 distancias_mm=None, automatico=False,
                 nota="A média usa a área tributária dos nós em contato. Não comprova a pressão local.")
    def resultado(estado, mensagem):
        return dict(dados, estado=estado, mensagem=mensagem)
    if C == 0:
        return resultado("sem_contato", "Sem reação de compressão no apoio.")
    if not A or centro is None:
        return resultado("sem_centro", "Reação sem área ou centro de pressão definido. Rever o contato.")
    if len(centro) != 2 or not all(isfinite(x) for x in centro):
        raise ValueError("Centro de pressão inválido.")
    u, v = B/2 - abs(centro[0]), L/2 - abs(centro[1])
    if min(u, v) < -1.e-7:
        raise ValueError("Centro de pressão fora da chapa.")
    dados["distancias_mm"] = [max(0., u), max(0., v)]
    if min(u, v) <= 1.e-7:
        return resultado("bordo", "Reação concentrada no bordo da chapa. A média depende da malha. "
                         "Reavaliar o contato e refinar a borda antes de aceitar a pressão.")
    # P >= C / (2 L u) e P >= C / (2 B v) pela faixa mais próxima do bordo.
    # No quadrante de canto, integrar a parte positiva de 1 - x/(3u) - y/(3v).
    # Seu trabalho mínimo vale C/3. A integral geométrica vale 3uv/2.
    area_max = min(area_liquida, 2*L*u, 2*B*v, 4.5*u*v)
    piso = 1000*C/area_max
    dados.update(p_inferior_MPa=piso, U_inferior=piso/referencia)
    if piso > referencia:
        return resultado("rever_pressao", "A posição da reação exige pico de pressão superior à referência "
                         "sem confinamento. Rever apoio e distribuição das reações.")
    if media > referencia:
        return resultado("rever_pressao", "A pressão média na área ativa supera a referência sem confinamento. "
                         "Reavaliar o apoio.")
    return resultado("indicativo", "A média e o limite inferior do pico são indicativos. "
                     "Conferir as regiões de contato separadamente.")
