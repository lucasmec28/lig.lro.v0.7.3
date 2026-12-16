"""Cotagem, localização e legibilidade da prancha na interface e no Word."""
from io import BytesIO

import pytest
from PIL import Image

from w250 import desenho31
from w250.dados import ler


@pytest.fixture
def textos(monkeypatch):
    """Verifica os limites reais dos glifos com a fonte usada no PNG."""
    desenho31._gerar.cache_clear()
    nomes = []
    caixas = []
    original = desenho31.Tela.texto

    def conferir(self, x, y, s, t=31, cor=desenho31.AZUL, a="mm", bold=False):
        original(self, x, y, s, t, cor, a, bold)
        caixa = self.d.textbbox((2*x, 2*y), s, font=self.fontes[t, bold], anchor=a)
        x0, y0, x1, y1 = caixa
        assert 0 <= x0 < x1 <= self.im.width, s
        assert 0 <= y0 < y1 <= self.im.height, s
        for nome, (i, j, k, l) in zip(nomes, caixas):
            assert x0 >= k or i >= x1 or y0 >= l or j >= y1, (nome, s)
        nomes.append(s)
        caixas.append(caixa)

    monkeypatch.setattr(desenho31.Tela, "texto", conferir)
    yield nomes
    desenho31._gerar.cache_clear()


@pytest.mark.parametrize("resumo,p,soldada,perna,esperado", [
    (dict(tipo="D32", t=19, diametro=31.75, furo=50, arruela=75, ta=9.5, graute=60,
          hef=100, solda="filetes", d=8, alma=6, recuo=5),
     dict(bx=560, by=680, h=550), False, None,
     {"340", "470", "50", "240", "370", "t 19", "g 60", "hef 100", "Furo Ø33,25", "Solta"}),
    (dict(tipo="D44", t=63, diametro=44.45, furo=60, arruela=100, ta=12.5, graute=70,
          hef=635, solda="total", d=0, alma=0),
     dict(bx=2000, by=2200, h=900, ex=650, ey=-420), True, 15,
     {"410", "550", "65", "280", "420", "t 63", "g 70", "hef 635", "Furo Ø45,95",
      "ex 650", "ey -420", "Soldada · perna 15", "Soldas   ·   Mesas PT   /   Alma PT"}),
    (dict(tipo="D38", t=44.5, diametro=38.1, furo=50, arruela=75, ta=12.5, graute=60,
          hef=600.25, solda="mista", d=0, alma=8),
     dict(bx=800.25, by=950.75, h=950, ex=-66.25, ey=115.5), True, 6.5,
     {"800,25", "950,75", "t 44,5", "hef 600,25", "Furo Ø39,6", "ex -66,25", "ey 115,5",
      "Soldada · perna 6,5", "Soldas   ·   Mesas PT   /   Alma 8"}),
])
def test_prancha_cotada(textos, resumo, p, soldada, perna, esperado):
    png = desenho31.desenhar(resumo, p, soldada, perna)
    with Image.open(BytesIO(png)) as im:
        assert im.format == "PNG" and im.size == (1700, 926)
        im.verify()
    assert esperado <= set(textos)


def test_prancha_reage_a_geometria_sem_alterar_o_resumo():
    r = ler("Bt44_5")["resumo"]
    p = dict(bx=800, by=950, ex=65, ey=-70, h=900)
    r0, p0 = dict(r), dict(p)
    solta = desenho31.desenhar(r, p)
    assert solta == desenho31.desenhar(r, p, False, 10)
    soldada = desenho31.desenhar(r, p, True)
    assert soldada == desenho31.desenhar(r, p, True, 6)
    assert len({solta, soldada, desenho31.desenhar(r, p, True, 8),
                desenho31.desenhar(dict(r, recuo=5), p),
                desenho31.desenhar(r, dict(p, ey=70))}) == 5
    assert r == r0 and p == p0


def test_prancha_preserva_placa_com_fuste_invalido(textos):
    desenho31.desenhar(ler("Bt44_5")["resumo"], dict(bx=0, by=700, h=-10))
    assert {"Conferir dimensões", "Chapa 340 × 470 × 44,5"} <= set(textos)
    assert "Fuste" not in textos


@pytest.mark.parametrize("ex,ey,cor", [(120, -60, desenho31.VERDE),
                                       (-255, 30, desenho31.COBRE)])
def test_locacao_em_escala_e_placa_fora_do_fuste(monkeypatch, ex, ey, cor):
    """O sinal de Y se inverte na tela. A origem das cotas é o centro do fuste."""
    retangulos = []
    tela = desenho31.Tela(500)
    monkeypatch.setattr(tela, "ret", lambda *args: retangulos.append(args))
    desenho31._locacao(tela, 340, 470, 120, 185, 800, 950, ex, ey, 900)
    fuste, placa = retangulos[:2]
    escala = (fuste[2]-fuste[0])/800
    assert (placa[2]-placa[0])/escala == pytest.approx(340)
    assert (placa[3]-placa[1])/escala == pytest.approx(470)
    assert (placa[0]+placa[2]-fuste[0]-fuste[2])/(2*escala) == pytest.approx(ex)
    assert (placa[1]+placa[3]-fuste[1]-fuste[3])/(2*escala) == pytest.approx(-ey)
    assert placa[5] == cor
