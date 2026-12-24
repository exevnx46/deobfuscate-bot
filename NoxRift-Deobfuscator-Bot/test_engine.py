import unittest
from engine import clean_code, deobfuscate_code, detect_language, detect_obfuscation


class EngineTests(unittest.IsolatedAsyncioTestCase):
    def test_detects_lua_loadstring(self):
        result = detect_obfuscation("local x = loadstring('print(1)')", "Lua")
        self.assertTrue(any("تنفيذ" in signal for signal in result["signals"]))

    def test_detects_js_base64(self):
        result = detect_obfuscation("const x = atob('SGVsbG8=');", "JavaScript")
        self.assertTrue(any("Base64" in signal for signal in result["signals"]))

    def test_language_by_extension(self):
        self.assertEqual(detect_language("print('x')", "sample.luau"), "Luau")

    async def test_decodes_base64_named_lua_variable(self):
        source = 'local base64Encoded = "SGVsbG8gTm94UmlmdA=="\nprint(base64Encoded)'
        output, notes = await deobfuscate_code(source, "Lua")
        self.assertIn('"Hello NoxRift"', output)
        self.assertTrue(any("Base64" in note for note in notes))

    async def test_does_not_decode_plain_text(self):
        source = 'local base64Encoded = "Hello NoxRift"\nprint(base64Encoded)'
        output, _ = await deobfuscate_code(source, "Lua")
        self.assertEqual(output.count("Hello NoxRift"), 1)

    async def test_invalid_base64_preserved(self):
        source = 'local base64Encoded = "%%%not-base64%%%"'
        output, _ = await deobfuscate_code(source, "Lua")
        self.assertIn("%%%not-base64%%%", output)

    def test_clean_newlines(self):
        self.assertEqual(clean_code("print(1)  \r\n\r\n", "Lua"), "print(1)\n")


if __name__ == "__main__":
    unittest.main()
