import unittest

from tools.l10n import qml


class TokenizerTest(unittest.TestCase):
    def test_strings_and_comments_do_not_break_balance(self):
        text = 'Item { text: "a { b : c" // x }}\n /* y { */ property int n: 1 }'
        toks = qml.tokenize(text)
        self.assertTrue(any(t.kind == "string" for t in toks))
        self.assertFalse(any(t.kind == "ident" and t.value == "y" for t in toks))


class WrapTest(unittest.TestCase):
    def wrap(self, text):
        analysis = qml.analyze(text)
        return qml.wrap_text(analysis), analysis

    def test_words_section_chip_are_wrapped(self):
        text = '''Item {
    Words { text: "Hello"; color: red }
    Section { text: "Look" }
    Chip { text: "Ready" }
}'''
        out, analysis = self.wrap(text)
        self.assertIn('Words { text: Tr.t("Hello"); color: red }', out)
        self.assertIn('Section { text: Tr.t("Look") }', out)
        self.assertIn('Chip { text: Tr.t("Ready") }', out)
        self.assertEqual(analysis.static_keys, {"Hello", "Look", "Ready"})

    def test_other_components_are_left_alone(self):
        text = 'Item { Text { text: "raw log" } Rectangle { text: "x" } }'
        out, analysis = self.wrap(text)
        self.assertEqual(out, text)
        self.assertEqual(analysis.edits, [])

    def test_block_binding_is_never_wrapped(self):
        text = '''Words {
    text: {
        if (a)
            return "A build runs"
        return "Tasks run"
    }
}'''
        out, analysis = self.wrap(text)
        self.assertEqual(out, text)
        self.assertEqual(analysis.edits, [])
        self.assertEqual([e.prop for e in analysis.dynamic], ["text"])

    def test_multiline_ternary_is_one_expression(self):
        text = '''Words {
    text: a === "x" ? "One " + b
        : a === "y" ? "Two"
        : "Three"
}'''
        out, analysis = self.wrap(text)
        self.assertEqual(len(analysis.edits), 1)
        self.assertTrue(out.startswith("Words {\n    text: Tr.t(a === \"x\" ? \"One \" + b"))
        self.assertIn(': "Three")', out)
        self.assertTrue(out.rstrip().endswith("}"))

    def test_concatenation_across_lines(self):
        text = '''Words {
    text: "A " + b
          + " C"
}'''
        out, analysis = self.wrap(text)
        self.assertIn('text: Tr.t("A " + b\n          + " C")', out)

    def test_string_with_colon_and_brace(self):
        text = 'Words { text: x ? "a: {b}" : "c" }'
        out, analysis = self.wrap(text)
        self.assertEqual(len(analysis.edits), 1)
        self.assertIn('Tr.t(x ? "a: {b}" : "c")', out)

    def test_attached_properties(self):
        text = '''Words {
    text: "Version"
    Accessible.name: "Version " + text
    ToolTip.text: "Based on Peanuts Native " + backend.version
}'''
        out, analysis = self.wrap(text)
        self.assertIn('Accessible.name: Tr.t("Version " + text)', out)
        self.assertIn('ToolTip.text: Tr.t("Based on Peanuts Native " + backend.version)', out)
        self.assertEqual(len(analysis.edits), 3)

    def test_dialogs_and_field(self):
        text = '''Window {
    title: "Peanuts Native Builder"
    FileDialog { id: f; title: "Choose files" }
    FolderDialog { title: "Choose a folder" }
    Field { label: "Name"; hint: "Six digits" }
    TextField { placeholderText: "Search" }
}'''
        out, analysis = self.wrap(text)
        self.assertIn('title: Tr.t("Peanuts Native Builder")', out)
        self.assertIn('title: Tr.t("Choose files")', out)
        self.assertIn('title: Tr.t("Choose a folder")', out)
        self.assertIn('label: "Name"; hint: Tr.t("Six digits")', out)
        self.assertIn('placeholderText: Tr.t("Search")', out)

    def test_forwarded_props_are_catalogued_not_wrapped(self):
        text = '''Setting { title: "Theme"; value: "Follows Windows." }
Toggle { title: "Motion"; onText: "On"; offText: "Off" }
Segmented { choices: ["System", "Light", "Dark"] }
Choice { title: "Mode"; choices: ["Show what it needs", "Do nothing"].map(w => ({ key: w, label: w })) }
'''
        out, analysis = self.wrap(text)
        self.assertEqual(out, text)
        for key in ["Theme", "Follows Windows.", "Motion", "On", "Off", "System", "Light", "Dark", "Mode", "Show what it needs", "Do nothing"]:
            self.assertIn(key, analysis.static_keys)

    def test_nested_objects_both_wrapped(self):
        text = 'Item { Column { Words { text: "Inner" } } Words { text: "Outer" } }'
        out, _ = self.wrap(text)
        self.assertIn('Words { text: Tr.t("Inner") }', out)
        self.assertIn('Words { text: Tr.t("Outer") }', out)

    def test_static_keys_ternary_branches(self):
        self.assertEqual(qml.static_keys('a ? "One" : b ? "Two" : "Three"'), {"One", "Two", "Three"})
        self.assertEqual(qml.static_keys('"A " + b'), set())
        self.assertEqual(qml.static_keys('x || ""'), {""})

    def test_looks_like_ui_text(self):
        self.assertTrue(qml.looks_like_ui_text("Build"))
        self.assertFalse(qml.looks_like_ui_text(" Building "))
        self.assertFalse(qml.looks_like_ui_text("game.tsv"))
        self.assertFalse(qml.looks_like_ui_text("image://icon/x"))
        self.assertTrue(qml.looks_like_ui_text("Settings › About phone"))


if __name__ == "__main__":
    unittest.main()
