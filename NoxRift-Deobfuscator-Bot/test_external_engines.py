import unittest
from external_engines import detect_engine, available_engines


class SpecialistEngineTests(unittest.TestCase):
    def test_detects_prometheus_vm_markers(self):
        key, label = detect_engine("local x = Vmify(function() return 1 end)")
        self.assertEqual(key, "unprom")
        self.assertIn("Prometheus", label)

    def test_detects_luraph_header(self):
        key, label = detect_engine("-- Luraph Obfuscator v15.1")
        self.assertEqual(key, "luraph")
        self.assertIn("Luraph", label)

    def test_detects_luraph_macro(self):
        self.assertEqual(detect_engine("local x = LPH_ENCSTR(\"abc\")")[0], "luraph")

    def test_detects_wad_marker(self):
        key, label = detect_engine("-- WeAreDevs WAD v1.0.0")
        self.assertEqual(key, "wad")
        self.assertIn("WAD", label)

    def test_unknown_vm_is_not_misrouted(self):
        self.assertEqual(detect_engine("local x = custom_vm_dispatch()"), (None, None))

    def test_engine_status_is_boolean(self):
        self.assertEqual(set(available_engines()), {"wad", "unprom", "luraph"})\n        self.assertTrue(all(isinstance(v, bool) for v in available_engines().values()))


if __name__ == "__main__":
    unittest.main()
