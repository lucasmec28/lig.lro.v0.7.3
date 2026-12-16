"""Estado de revisão por família, independente da miniatura e do projeto."""
import unittest
from w_gusset_overlay.lro.catalogue_ui import FAMILIES, VALIDATED_LOCAL, catalogue_card_key


class TestCatalogueBorders(unittest.TestCase):
    def test_local_status(self):
        ids = {family.id for family in FAMILIES}
        self.assertTrue(VALIDATED_LOCAL <= ids)
        self.assertEqual(ids - VALIDATED_LOCAL, {
            "single_plate", "column_web_double_cover", "beam_web_double_cover",
            "base_plate_fixed", "base_plate_w_analytical",
            "base_plate_channel", "beam_on_beam", "seated_variants",
            "welded_coverplate_splice",
        })
        self.assertEqual(len({catalogue_card_key(x) for x in ids}), len(FAMILIES))
        for x in ids:
            status = "validada" if x in VALIDATED_LOCAL else "pendente"
            self.assertEqual(catalogue_card_key(x), f"lro_{status}_{x}")

    def test_biaxial_scope_is_local(self):
        from w_gusset_overlay.lro.catalogue_ui import BASE_NOTES
        family = next(f for f in FAMILIES if f.id == "base_w_biaxial")
        self.assertEqual(catalogue_card_key(family.id), "lro_validada_base_w_biaxial")
        self.assertEqual(family.route_select_value, "Base W sem enrijecedores · flexão biaxial")
        for trecho in ("W 250 × 44,8", "filetes", "arruelas soldadas", "triagem",
                       "Penetração total", "Sem aprovação automática"):
            self.assertIn(trecho, family.scope_caption)
        self.assertIn("triagem", BASE_NOTES[family.id])

    def test_unknown_starts_pending(self):
        self.assertEqual(catalogue_card_key("nova"), "lro_pendente_nova")
