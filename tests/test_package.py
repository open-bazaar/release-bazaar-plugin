import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from scripts.package import package_plugin


class PackagePluginTests(unittest.TestCase):
    def _write_plugin(self, root: Path, manifest: dict, files: dict[str, str]) -> None:
        (root / "plugin.json").write_text(json.dumps(manifest), encoding="utf-8")
        for rel, content in files.items():
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")

    def test_packages_harness_prerelease_deterministically(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_plugin(
                root,
                {
                    "id": "harness-demo",
                    "name": "Demo Harness",
                    "kind": "harness",
                    "version": "0.4.0-rc.1",
                    "apiVersion": 1,
                    "minHostVersion": "0.4.0-rc.1",
                    "license": "Apache-2.0",
                    "main": "index.js",
                },
                {
                    "LICENSE": "Apache-2.0\n",
                    "index.js": "export async function inspect() {}\n",
                    "README.md": "ignored\n",
                },
            )
            out = package_plugin(root, event_name="push", ref_name="v0.4.0-rc.1", ref_type="tag")
            self.assertEqual(out["tag"], "v0.4.0-rc.1")
            self.assertEqual(out["prerelease"], "true")
            self.assertTrue(Path(out["zip-path"]).is_file())
            self.assertTrue(Path(out["checksums-path"]).is_file())
            with zipfile.ZipFile(out["zip-path"]) as zf:
                names = zf.namelist()
                self.assertIn("plugin.json", names)
                self.assertIn("index.js", names)
                self.assertIn("LICENSE", names)
                self.assertNotIn("README.md", names)

    def test_rejects_tag_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_plugin(
                root,
                {
                    "id": "channel-demo",
                    "name": "Demo Channel",
                    "kind": "channel",
                    "version": "1.0.0",
                    "apiVersion": 1,
                    "minHostVersion": "0.4.0-rc.1",
                    "license": "Apache-2.0",
                    "main": "index.js",
                },
                {"LICENSE": "Apache-2.0\n", "index.js": "export function start() {}\n"},
            )
            with self.assertRaises(SystemExit):
                package_plugin(root, input_tag="v1.0.1")

    def test_rejects_missing_license(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_plugin(
                root,
                {
                    "id": "channel-demo",
                    "name": "Demo Channel",
                    "kind": "channel",
                    "version": "1.0.0",
                    "apiVersion": 1,
                    "minHostVersion": "0.4.0-rc.1",
                    "license": "Apache-2.0",
                    "main": "index.js",
                },
                {"index.js": "export function start() {}\n"},
            )
            with self.assertRaises(SystemExit):
                package_plugin(root)


if __name__ == "__main__":
    unittest.main()
