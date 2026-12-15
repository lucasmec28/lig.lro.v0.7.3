"""Verificações de detalhe sem Streamlit, arquivos de estudo ou motor de cálculo."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace
import unittest

ARQUIVO = Path(__file__).resolve().parents[1] / "base_analitica_overlay/lro/base_medidas.py"
SPEC = importlib.util.spec_from_file_location("base_medidas", ARQUIVO)
medidas = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(medidas)


def exemplo(**mudancas):
    dados = dict(
        db='3/4"', fc=30, grout=60, h_grout=40, hef=400, fy_rod=250, fu_rod=400,
        b=320, l=450, tp=25, ex=40, ey=40, weld=True, leg_f=6, leg_w=5,
        m_xm=150, m_xp=150, m_ym=150, m_yp=150, h_bloco=700,
    )
    perfil = SimpleNamespace(d=266, bf=148, tf=13, tw=7.6)
    return medidas.a03(dados | mudancas, perfil, dict(df=33, washer_side=50, washer_t=6.3))


def quadro(v):
    return {r[0]: r[1:] for r in medidas.linhas(v)}


class MedidasW(unittest.TestCase):
    def test_sete_bitolas_e_nota_h(self):
        for db, fck, h, passo, barra, da in (
            ("3/4", "20", "40", "125", "10", "207,75"),
            ("7/8", "20", "50", "100", "10", "214,5"),
            ("1", "25", "60", "125", "12,5", "213,75"),
            ("1 1/4", "25", "60", "100", "12,5", "239,5"),
            ("1 1/2", "25", "70", "150", "16", "278"),
            ("1 3/4", "25", "80", "125", "16", "321,5"),
            ("2", "30", "90", "100", "16", "387,5"),
        ):
            with self.subTest(db=db):
                v = exemplo(db=db + '"')
                q = quadro(v)
                self.assertEqual(q["Concreto · fck (MPa)"][1], fck)
                self.assertEqual(q["Graute · eₙ"][3], h)
                self.assertEqual(q["Armadura · Ø"][1], barra)
                self.assertEqual(q["Armadura · passo S"][2], passo)
                self.assertEqual(q["Eixos haste–barra · dₐ"][2], da)
                self.assertTrue(all(len(r) == 5 and all(isinstance(c, str) for c in r)
                                    for r in medidas.linhas(v)))

    def test_furo_da_arruela_usa_diametro_fisico(self):
        q = quadro(exemplo(db='7/8"'))
        self.assertEqual(q["Furo da arruela · Ø"][0], "23,725")
        self.assertEqual(q["Furo da placa · Ø"][0], "33")
        self.assertEqual(q["Furo da placa · Ø"][3], "40")

    def test_largura_incompativel_com_arranjo_tabelado(self):
        v = exemplo()
        q = quadro(v)
        self.assertEqual(q["Placa B · x"][:3], ("320", "173", "—"))
        self.assertIn("160", q["Placa B · x"][3])
        self.assertIn("426", q["Placa L · y"][3])
        self.assertIn("A largura adotada atende", " ".join(medidas.notas(v)))
        self.assertIn("Rever a largura", " ".join(medidas.notas(exemplo(b=160))))
        self.assertIn("dimensões positivas", medidas.ajudas(exemplo(l=0))["h_bloco"])
        self.assertEqual(q["Eixo à mesa em y"][0], "52")
        self.assertEqual(q["Passo em x · a₂"][0], "240")

    def test_bloco_nota_e_e_eixos(self):
        q = quadro(exemplo(m_xm=30, m_xp=250))
        self.assertEqual(q["Bloco · Nb em y"][:2], ("750", "900"))
        self.assertEqual(q["Bloco · Bb em x"][:2], ("600", "480"))
        self.assertEqual(q["Bloco · altura Ab"][:2], ("700", "900"))
        self.assertEqual(q["Eixo à face x · a₃"][0], "70")
        q = quadro(exemplo(l=1000, m_ym=150, m_yp=170))
        self.assertEqual(q["Bloco · Nb em y"][:2], ("1320", "1160"))
        self.assertEqual(q["Bloco · altura Ab"][1], "1320")

    def test_filetes_menor_espessura_e_borda(self):
        for tp, t, esperado in (
            (20, 6.29, (3, 6.29)), (20, 6.3, (3, 4.8)), (20, 12.5, (5, 11)),
            (20, 19, (6, 17.5)), (25, 20, (8, 18.5)), (10, 20, (5, 18.5)),
        ):
            self.assertEqual(medidas.limites_filete(tp, t), esperado)
        self.assertEqual(quadro(exemplo(weld=False))["Filete · mesa"][0], "—")

    def test_graute_e_escopo(self):
        v = exemplo(fc=32.5, grout=64)
        self.assertIn("65 MPa", medidas.ajudas(v)["grout"])
        self.assertEqual(quadro(v)["Graute (MPa)"][:2], ("64", "65"))
        texto = " ".join(medidas.notas(v))
        for trecho in ("abaixo do mínimo", "f′c", "6118", "fuste", "fundação", "arruela solta"):
            self.assertIn(trecho, texto)

    def test_sem_interpolacao_e_durante_edicao(self):
        for valor in (0, -10, None):
            v = exemplo(db="M20", fc=valor, l=valor, tp=valor, m_xp=valor, ey=valor)
            q = quadro(v)
            self.assertEqual(q["Armadura · Ø"][1], "—")
            self.assertEqual(q["Graute (MPa)"][1], "—")
            self.assertEqual(q["Bloco · Nb em y"][1], "—")
            self.assertIn("fora da Tabela 18", " ".join(medidas.notas(v)))
            self.assertTrue(medidas.ajudas(v)["grout"])

    def test_estudo_gr55_com_excentricidade_do_fuste(self):
        r = dict(tipo="D38", diametro=38.1, t=32, d=10, furo=50, arruela=75,
                 ta=12.5, hef=400, graute=60)
        obj = dict(resumo=r, hastes=[dict(x_mm=120, y_mm=-185)])
        p = dict(bx=700, by=800, ex=60, ey=-50, h=900, fck=25, fc_aci=32)
        v = medidas.a11(obj, dict(painel=p, graute_MPa=50))
        q = quadro(v)
        self.assertEqual(q["Borda x / y · a₁"][0], "50 / 50")
        self.assertEqual(q["Eixo à face x · a₃"][0], "170")
        self.assertEqual(q["Bloco · Nb em y"][:2], ("800", "1300"))
        self.assertEqual(q["Bloco · Bb em x"][:2], ("700", "640"))
        self.assertEqual(q["Graute (MPa)"][:2], ("50", "50"))
        self.assertEqual(q["Arruela · lado × t"][3], "90 × 9,5")
        self.assertEqual(q["Embutimento hef"][0], "400")
        self.assertEqual(q["Haste · h₁ / h₂"][0], "—")
        self.assertIn("Gr. 55", " ".join(medidas.notas(v)))


if __name__ == "__main__":
    unittest.main()
