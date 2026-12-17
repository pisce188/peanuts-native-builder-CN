import unittest

from tools.l10n import sync


class SyncTest(unittest.TestCase):
    def test_generated_tree_is_current_and_translations_complete(self):
        self.assertEqual(sync.main(["--check", "--strict"]), 0)

    def test_patches_are_applied_to_a_copy(self):
        with self.assertRaises(sync.SyncError):
            sync.apply_patches("Main.qml", "no anchors here")


if __name__ == "__main__":
    unittest.main()
