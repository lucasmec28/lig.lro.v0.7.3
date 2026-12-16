import json, unittest, math
from w250.modelo.ancoragem import avaliar, armadura_dedicada, interacao, cenarios
from w250.modelo.premissas import memoria
from w250.dados import ler, casos, correspondente


class Teste(unittest.TestCase):
    def test_equilibrio(self):
        fs = casos()
        self.assertEqual(len(fs), 52)
        for arq in fs:
            v = ler(arq)
            r = v["resumo"]
            hs = v["hastes"]
            self.assertFalse(r["automatico"])
            self.assertLess(r["residuo"], 1.0e-7)
            self.assertLess(r["errF"], 0.1)
            self.assertLess(r["errM"], 20)
            self.assertEqual(len(v["cordoes"]), 8)
            self.assertEqual(len(hs), 4)
            for k in ["Vx", "Vy"]:
                self.assertAlmostEqual(sum(h[k + "_kN"] for h in hs), r[k], places=5)
            self.assertAlmostEqual(
                sum(h["T_kN"] for h in hs) - r["C"], -r["N"], places=5
            )
            self.assertAlmostEqual(r["qsd"] / r["qrd"], r["Uq"])
            self.assertAlmostEqual(max(c["Uq"] for c in v["cordoes"]), r["Uq"])
            for j, h in enumerate(hs):
                self.assertAlmostEqual(h["V_kN"], math.hypot(h["Vx_kN"], h["Vy_kN"]))
                self.assertAlmostEqual(
                    h["sig_MPa"],
                    1000
                    * (
                        h["T_kN"] / h["raiz_mm2"]
                        + h["V_kN"] * h["braco_mm"] / h["W_mm3"]
                    ),
                )

    def test_painel(self):
        self.assertEqual(len(cenarios), 7)
        for nome in casos():
            v = ler(nome)
            for chave, conf in cenarios.items():
                x, y, u, w = conf
                a = avaliar(v, x, y, ex=u, ey=w)
                self.assertEqual(a["painel"]["bx"], x)
                json.dumps(a, allow_nan=False)
                self.assertFalse(a["automatico"])
                self.assertFalse(a["armadura"]["credito"])
                if nome == "C1ct":
                    # O contato de faces é apenas sensibilidade no acervo.
                    # A MC exige a transferência integral pelas soldas.
                    with self.assertRaisesRegex(ValueError, "transferência integral"):
                        memoria(v, a)
                else:
                    self.assertIn("Premissas", memoria(v, a))

    def test_solda_sem_teto(self):
        self.assertGreater(ler("Bt32")["resumo"]["Uq"], 1.45)
        self.assertLess(ler("T1t32")["resumo"]["Uq"], 0.8)
        self.assertLess(
            abs(ler("Bt32")["resumo"]["Uq"] - ler("BI")["resumo"]["Uq"]), 0.002
        )
        self.assertLess(ler("Bt63")["resumo"]["Uq"], 1.0)
        self.assertGreater(ler("Bt63r")["resumo"]["Uq"], 1.0)

    def test_armadura(self):
        v = ler("Bt32")
        a = avaliar(v)
        with self.assertRaises(ValueError):
            armadura_dedicada(v, a, [201] * 4, 420)
        with self.assertRaises(ValueError):
            armadura_dedicada(v, a, [0] * 4, 420, True)
        # Área igual à necessária para cada haste, sem acréscimo de cone.
        q = armadura_dedicada(v, a, a["armadura"]["As_por_haste_mm2"], 420.0, True)
        self.assertAlmostEqual(q["UN"], 1.0)
        self.assertGreater(q["U"], 1.0)
        self.assertEqual(q["UV"], a["painel"]["UV"])
        self.assertFalse(q["automatico"])
        b = armadura_dedicada(v, a, [201] * 4, 420.0, True)
        self.assertAlmostEqual(b["UN"], v["resumo"]["Tmax"] / (0.75 * 420 * 201 / 1000))
        self.assertGreater(a["painel"]["U"], 1.0)
        self.assertNotIn("armadura_alternativa", a)

    def test_interacao(self):
        for a, b, c in [
            (0.2, 1.0, 1.0),
            (0.201, 1.0, 1.201 / 1.2),
            (0.5, 0.7, 1.0),
            (1.1, 0.1, 1.1),
            (0.2, 0.2, 0.2),
        ]:
            self.assertAlmostEqual(interacao(a, b), c)
            self.assertAlmostEqual(interacao(b, a), c)

    def test_limites(self):
        v = ler("T1t32")
        for kwargs in [
            dict(bx=339),
            dict(ex=200),
            dict(h=399),
            dict(fck=-2),
            dict(ey=math.nan),
        ]:
            with self.assertRaises(ValueError):
                avaliar(v, **kwargs)
        self.assertGreater(avaliar(v)["apoio"]["Umedia"], 1.0)
        self.assertEqual(avaliar(ler("T1t44_5"))["apoio"]["Umedia"], 0.0)

    def test_fuste(self):
        v = ler("T1t32")
        an = avaliar(v)["painel"]
        am = avaliar(v, 900, 1050)["painel"]
        self.assertGreater(an["U"], 1.0)
        self.assertLess(am["U"], 1.0)
        self.assertAlmostEqual(an["grupo"]["phi_Ncb_kN"], 173.181531, places=5)
        self.assertAlmostEqual(an["grupo"]["red_sobreposicao_real"], 0.3925)

    def test_reuso(self):
        args = dict(
            acoes=[-100.0, 15 / 2**0.5, 15 / 2**0.5, 12.0, -16.0],
            t=32,
            d=10,
            tipo="D38",
            i=8,
            hef=400.0,
            escala=1.0,
            curta=False,
        )
        self.assertEqual(correspondente(args), "Bt32")
        self.assertIsNone(correspondente(dict(args, hef=401.0)))
        self.assertIsNone(
            correspondente(
                dict(args, acoes=[-101.0, 15 / 2**0.5, 15 / 2**0.5, 12.0, -16.0])
            )
        )
        self.assertEqual(correspondente(dict(args, escala=2.0)), "Bhard")
