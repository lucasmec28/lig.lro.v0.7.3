"""Chumbadores UNC com porca pesada do modelo de quatro hastes.

O código identifica a linha de diâmetro nominal da Tabela 18 corrigida da
NBR 8800:2024. Usa-se o diâmetro físico da rosca em polegadas nas contas.
A tabela de detalhe da NBR permanece disponível para comparação em base_medidas.
F1554 Gr. 55 e verificação local da ancoragem exigem avaliação específica.
"""
from typing import NamedTuple


class Bitola(NamedTuple):
    nome: str
    # Dimensões efetivas do modelo em mm. Arruela quadrada, furo na chapa.
    db: float
    furo: float
    lado: float
    ta: float
    gr: float
    # Áreas em pol². Rosca UNC e apoio líquido da porca enterrada.
    At: float
    Ar: float
    Abr: float
    # ASME B18.2.2-2010. Distâncias entre faces e vértices, altura em pol.
    fmin: float
    fmax: float
    vertices: float
    altura: float
    # Borda da placa medida ao eixo. Piso dos semipassos e afastamentos
    # dos eixos das hastes até o contorno do perfil, em mm.
    borda: float
    ax_min: float
    ay_min: float
    dx: float
    dy: float

    @property
    def k(self):
        # ASME B18.2.2-2010, 3.8.1. Desvio de posição em fração de Fmáx.
        return .04 if self.db <= 38.1 else .06


# At e Ar da série UNC do Thread Pitch Chart (Portland Bolt).
# Abr do AISC Design Guide 1, 3ª edição, Tabela 4-2.
# A geometria efetiva das três opções históricas preserva seus respectivos
# mapas do MEF. Conferir as diferenças em relação à Tabela 18 na tela e na MC.
BITOLAS = {
    "D19": Bitola("3/4″", 19.05, 33., 50., 6.3, 40., .334, .302, .911,
                  1.212, 1.250, 1.443, .758, 40., 75., 110., 35., 45.),
    "D22": Bitola("7/8″", 22.225, 40., 65., 6.3, 50., .462, .419, 1.19,
                  1.394, 1.438, 1.660, .885, 45., 90., 130., 42.5, 52.5),
    "D25": Bitola("1″", 25.4, 45., 75., 8., 60., .606, .551, 1.50,
                  1.575, 1.625, 1.876, 1.012, 50., 100., 150., 47.5, 57.5),
    "D32": Bitola("1 1/4″", 31.75, 50., 75., 9.5, 60., .969, .890, 2.24,
                  1.938, 2.000, 2.309, 1.251, 50., 120., 185., 46., 52.),
    "D38": Bitola("1 1/2″", 38.1, 50., 75., 12.5, 60., 1.405, 1.294, 3.12,
                  2.300, 2.375, 2.742, 1.505, 50., 120., 185., 46., 52.),
    "D44": Bitola("1 3/4″", 44.45, 60., 100., 12.5, 70., 1.90, 1.74, 4.14,
                  2.662, 2.750, 3.175, 1.759, 65., 140., 210., 66., 77.),
    "D50": Bitola("2″", 50.8, 80., 125., 16., 90., 2.50, 2.30, 5.32,
                  3.025, 3.125, 3.608, 2.013, 100., 150., 225., 72.5, 82.5),
}
