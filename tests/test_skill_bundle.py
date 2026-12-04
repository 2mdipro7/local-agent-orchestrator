import tempfile
import unittest
from pathlib import Path
import zipfile

from skill_bundle import SKILL, build_skill_bundle


class SkillBundleTests(unittest.TestCase):
    def test_bundle_contains_only_canonical_skill_and_is_repeatable(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            one = build_skill_bundle(Path(directory) / 'one.zip', root)
            two = build_skill_bundle(Path(directory) / 'two.zip', root)
            self.assertEqual(one.read_bytes(), two.read_bytes())
            with zipfile.ZipFile(one) as archive:
                self.assertIsNone(archive.testzip())
                self.assertEqual(archive.namelist(), ['orchestrator/SKILL.md'])
                self.assertEqual(archive.read('orchestrator/SKILL.md'), (root / SKILL).read_bytes())

    def test_missing_or_invalid_skill_does_not_create_package(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            destination = root / 'out.zip'
            with self.assertRaises(FileNotFoundError):
                build_skill_bundle(destination, root)
            source = root / SKILL
            source.parent.mkdir(parents=True)
            for data in (b'not a skill', b'x' * 32769):
                source.write_bytes(data)
                with self.assertRaises(ValueError):
                    build_skill_bundle(destination, root)
                self.assertFalse(destination.exists())


if __name__ == '__main__':
    unittest.main()
