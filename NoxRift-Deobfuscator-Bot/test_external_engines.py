import unittest
from external_engines import detect_engine, available_engines


class SpecialistEngineTests(unittest.TestCase):
    def test_detects_moonveil_2026(self):
        key, label = detect_engine("-- This script was generated using the MoonVeil Obfuscator v2.0.26")
        self.assertEqual(key, "moonveil")
        self.assertIn("MoonVeil 2.0.26", label)

    def test_does_not_claim_other_moonveil_versions(self):
        self.assertEqual(detect_engine("-- MoonVeil Obfuscator v1.4.5"), (None, None))
        self.assertEqual(detect_engine("-- MoonVeil Obfuscator v2.1.0"), (None, None))

    def test_detects_prometheus_vm_markers(self):
        key, label = detect_engine("local x = Vmify(function() return 1 end)")
        self.assertEqual(key, "unprom")
        self.assertIn("Prometheus", label)

    def test_detects_luraph_header(self):
        key, label = detect_engine("-- Luraph Obfuscator v15.1")
        self.assertEqual(key, "luraph")
        self.assertIn("Luraph", label)

    def test_detects_luraph_macro(self):
        self.assertEqual(detect_engine('local x = LPH_ENCSTR("abc")')[0], "luraph")

    def test_detects_wad_marker(self):
        key, label = detect_engine("-- WeAreDevs WAD v1.0.0")
        self.assertEqual(key, "wad")
        self.assertIn("WAD", label)

    def test_unknown_vm_is_not_misrouted(self):
        self.assertEqual(detect_engine("local x = custom_vm_dispatch()"), (None, None))

    def test_engine_status_is_boolean(self):
        status = available_engines()
        self.assertEqual(set(status), {"moonveil", "wad", "unprom", "luraph"})
        self.assertTrue(all(isinstance(v, bool) for v in status.values()))


if __name__ == "__main__":
    unittest.main()
