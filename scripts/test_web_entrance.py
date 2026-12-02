"""Webの版入口から日本語の単元・共通資料へ進めることを検証する。"""

import importlib.util
from html.parser import HTMLParser
from pathlib import Path
import unittest


spec = importlib.util.spec_from_file_location("web_entrance", Path(__file__).with_name("build-web-textbooks.py"))
web = importlib.util.module_from_spec(spec)
spec.loader.exec_module(web)


class Elements(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.elements = []
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        self.elements.append((tag, dict(attrs)))


class WebEntranceTest(unittest.TestCase):
    version = "materials-2026.12.02-123456789abc"

    @staticmethod
    def document(language="ja", unit=1, *, current=False, kind="M"):
        number = (f'<div class="resources"><span aria-current="page">{kind}{unit:02d}：Unit {unit}</span></div>'
                  if current else f'<span class="unit">{kind}{unit:02d}</span>')
        return (f'<html lang="{language}"><head><title>Unit {unit} — 教科書</title></head>'
                f'<body>{number}</body></html>').encode()

    def test_entrance_lists_japanese_units_and_guides_without_language_selection(self):
        source = web.release_portal(self.version, {
            "docs/one/index.html": self.document(),
            "docs/en/one/index.html": self.document("en"),
            "docs/common/help.html": self.document(),
            "docs/en/common/help.html": self.document("en"),
        })
        elements = Elements(source).elements
        self.assertFalse(any(tag in {"select", "option", "script"} or "hidden" in attrs for tag, attrs in elements))
        hrefs = [attrs["href"] for tag, attrs in elements if tag == "a"]
        self.assertEqual(["../../index.html", "docs/one/index.html", "docs/common/help.html"], hrefs)
        self.assertIn("言語は教科書の中で切り替えられます。", source)

    def test_current_and_legacy_unit_numbers_control_the_order(self):
        source = web.release_portal(self.version, {
            "docs/z/index.html": self.document(unit=1),
            "docs/a/index.html": self.document(unit=10, current=True),
            "docs/b/index.html": self.document(unit=2),
            "docs/c/index.html": self.document(unit=1, kind="F", current=True),
            "docs/d/index.html": self.document(unit=2, kind="F"),
        })
        hrefs = [attrs["href"] for tag, attrs in Elements(source).elements
                 if tag == "a" and attrs["href"].startswith("docs/")]
        self.assertEqual(["docs/z/index.html", "docs/b/index.html", "docs/a/index.html", "docs/c/index.html", "docs/d/index.html"], hrefs)
        self.assertIn('<span class="web-unit-number">M01</span>', source)
        self.assertIn('<span class="web-unit-number">M10</span><span>Unit 10</span>', source)

    def test_missing_japanese_units_cannot_produce_an_empty_entrance(self):
        with self.assertRaisesRegex(ValueError, "日本語の単元"):
            web.release_portal(self.version, {"docs/en/one/index.html": self.document("en"),
                                              "docs/common/help.html": self.document()})

    def test_banner_returns_to_unit_selection_without_entrance_script(self):
        self.assertNotIn("entrance.js", web.portal("index.html", "教科書", "本文"))
        decorated = web.decorate(self.document().decode(), f"versions/{self.version}/docs/one/index.html", self.version)
        self.assertNotIn("entrance.js", decorated)
        self.assertIn('<a href="../../index.html">この版の単元を選ぶ</a>', decorated)

    def test_missing_and_empty_progress_keys_keep_the_textbook_fallback(self):
        for body in ('<body>', '<body data-progress-key="">'):
            source = '<html><head></head>' + body + '</body></html>'
            for page in ('setup', 'troubleshooting'):
                decorated = web.decorate(source, f"versions/{self.version}/docs/common/{page}.html", self.version)
                self.assertIn(f'data-progress-key="web:{self.version}:jec-hybrid-common-{page}-v1"', decorated)

if __name__ == "__main__":
    unittest.main()
