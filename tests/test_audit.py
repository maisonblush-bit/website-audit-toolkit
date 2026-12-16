import tempfile
import unittest
from pathlib import Path

from audit import make_pdf, normalise_link, pdf_text, validate_public_url


class AuditTests(unittest.TestCase):
    def test_rejects_non_http_schemes(self):
        for url in ("file:///etc/passwd", "ftp://example.com", "javascript:alert(1)"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                validate_public_url(url)

    def test_rejects_localhost(self):
        with self.assertRaises(ValueError):
            validate_public_url("http://localhost")

    def test_rejects_private_ip(self):
        with self.assertRaises(ValueError):
            validate_public_url("http://127.0.0.1")

    def test_normalises_relative_link_and_removes_fragment(self):
        self.assertEqual(normalise_link("https://example.com/a", "../b#section"),
                         "https://example.com/b")

    def test_ignores_non_web_link(self):
        self.assertIsNone(normalise_link("https://example.com", "mailto:test@example.com"))

    def test_pdf_text_escapes_markup(self):
        self.assertEqual(pdf_text("<script>A & B</script>"),
                         "&lt;script&gt;A &amp; B&lt;/script&gt;")

    def test_pdf_builds_with_untrusted_page_content(self):
        report = {
            "start_url": "https://example.com/?a=1&b=2",
            "created": "2026-12-16 12:00 UTC",
            "pages": [{"url": "https://example.com/a?x=1&y=<2>",
                       "status": 200, "title": "A < B & C",
                       "description": "D & E", "missing_alt": 0, "error": ""}],
            "links": {},
        }
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "report.pdf"
            make_pdf(report, str(output))
            self.assertTrue(output.exists())
            self.assertGreater(output.stat().st_size, 0)


if __name__ == "__main__":
    unittest.main()
