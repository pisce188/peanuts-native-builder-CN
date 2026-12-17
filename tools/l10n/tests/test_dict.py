import tempfile
import unittest
from pathlib import Path

from tools.l10n.dict import (
    Catalog,
    CatalogError,
    Rule,
    load_catalog,
    qml_string,
    read_exact,
    read_patterns,
    zh_dict_qml,
)
import re


def rule(source, replacement):
    return Rule(source=source, replacement=replacement, compiled=re.compile(source))


class CatalogTest(unittest.TestCase):
    def test_exact_then_pattern_and_recursive_captures(self):
        cat = Catalog(
            exact={"A build runs": "有构建任务正在运行", "1 task waits": "，还有 1 个任务在等待"},
            rules=[
                rule(r"^(A build runs|Tasks run)(?: and (1 task waits|\d+ tasks wait))?\. Stop and close\?$", "$1$2。要停止并关闭吗？"),
                rule(r"^(\d+) tasks wait$", "，还有 $1 个任务在等待"),
            ],
        )
        self.assertEqual(cat.translate("A build runs. Stop and close?"), "有构建任务正在运行。要停止并关闭吗？")
        self.assertEqual(
            cat.translate("A build runs and 2 tasks wait. Stop and close?"),
            "有构建任务正在运行，还有 2 个任务在等待。要停止并关闭吗？",
        )
        self.assertEqual(cat.translate("Super Mario Odyssey"), "Super Mario Odyssey")

    def test_dollar_escape(self):
        cat = Catalog(exact={"Cost $5": "价格 $5"}, rules=[rule(r"^Price: (.*)$", "$1（$$）")])
        self.assertEqual(cat.translate("Cost $5"), "价格 $5")
        self.assertEqual(cat.translate("Price: $5"), "$5（$）")

    def test_missing_group_does_not_crash(self):
        cat = Catalog(exact={}, rules=[rule(r"^(A)(B)?$", "$1$2")])
        self.assertEqual(cat.translate("A"), "A")

    def test_recursion_depth_guard(self):
        cat = Catalog(exact={}, rules=[rule(r"^(.*)$", "<$1>")])
        self.assertEqual(cat.translate("x"), "<x>")


class TsvTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name, text):
        p = self.dir / name
        p.write_text(text, encoding="utf-8")
        return p

    def test_exact_roundtrip_and_comments(self):
        p = self.write("zh_CN.tsv", '# c\nBuild\t构建\n\nClose\t关闭\n')
        self.assertEqual(read_exact(p), {"Build": "构建", "Close": "关闭"})

    def test_duplicate_is_rejected(self):
        p = self.write("zh_CN.tsv", "Build\t构建\nBuild\t建造\n")
        with self.assertRaises(CatalogError):
            read_exact(p)

    def test_bad_pattern_is_rejected(self):
        p = self.write("p.tsv", "^(\t[$1\n")
        with self.assertRaises(CatalogError):
            read_patterns(p)

    def test_bad_replacement_is_rejected(self):
        p = self.write("p.tsv", "^(a)$\t$2\n")
        with self.assertRaises(CatalogError):
            read_patterns(p)

    def test_generated_qml_is_valid_js_shape(self):
        cat = Catalog(exact={"Build": '构建 "引号" \\ 反斜杠'}, rules=[rule(r"^Hi$", "你好")])
        qml = zh_dict_qml(cat)
        self.assertIn("readonly property var exact", qml)
        self.assertIn(qml_string("Build"), qml)
        self.assertIn('new RegExp("^Hi$", "g")', qml)


if __name__ == "__main__":
    unittest.main()
