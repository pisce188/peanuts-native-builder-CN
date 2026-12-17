import unittest

from tools.l10n import sync


class SyncTest(unittest.TestCase):
    def test_generated_tree_is_current_and_translations_complete(self):
        self.assertEqual(sync.main(["--check", "--strict"]), 0)

    def test_patches_are_applied_to_a_copy(self):
        with self.assertRaises(sync.SyncError):
            sync.apply_patches("Main.qml", "no anchors here")

    def test_build_steps_and_problem_texts_are_translated(self):
        import re
        from tools.l10n.dict import load_catalog
        catalog = load_catalog(sync.EXACT_TSV, sync.PATTERNS_TSV)
        source = (sync.ROOT / "crates" / "build" / "src" / "build.rs").read_text(encoding="utf-8")
        steps = re.search(r"pub const STEPS:.*?\];", source, re.S).group(0)
        labels = re.findall(r'\("[a-z]+", "([^"]+)", \d+\)', steps)
        self.assertEqual(len(labels), 9)
        for label in labels:
            self.assertNotEqual(catalog.translate(label), label, label)


if __name__ == "__main__":
    unittest.main()
