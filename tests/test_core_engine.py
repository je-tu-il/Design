import unittest
from core_engine import export_css_tokens

class TestDesign(unittest.TestCase):
    def test_tokens(self):
        tok = {"color": {"primary": "#3b82f6", "background": "#0f172a"}}
        css = export_css_tokens(tok)
        self.assertIn("--color-primary: #3b82f6;", css)

if __name__ == "__main__":
    unittest.main()
