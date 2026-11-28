import tempfile
import unittest
import zipfile
from pathlib import Path

from scripts.package import package_plugin


def _toml_lines(manifest: dict) -> str:
    lines: list[str] = []
    for key, val in manifest.items():
        if isinstance(val, bool):
            lines.append(f"{key} = {'true' if val else 'false'}")
        elif isinstance(val, int):
            lines.append(f"{key} = {val}")
        elif isinstance(val, str):
            escaped = val.replace("\\", "\\\\").replace('"', '\\"')
            lines.append(f'{key} = "{escaped}"')
        else:
            raise TypeError(f"unsupported test manifest value: {val!r}")
    return "\n".join(lines) + "\n"


class PackagePluginTests(unittest.TestCase):
    def _write_plugin(self, root: Path, manifest: dict, files: dict[str, str]) -> None:
        (root / "plugin.toml").write_text(_toml_lines(manifest), encoding="utf-8")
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
                    "api_version": 1,
                    "min_host_version": "0.4.0-rc.1",
                    "license": "Apache-2.0",
                    "main": "index.lua",
                },
                {
                    "LICENSE": "Apache-2.0\n",
                    "index.lua": "return { inspect = function() return { available = true } end }\n",
                    "helper_test.lua": "-- excluded test\n",
                    "unit.spec.lua": "-- excluded spec\n",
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
                self.assertIn("plugin.toml", names)
                self.assertIn("index.lua", names)
                self.assertIn("LICENSE", names)
                self.assertNotIn("README.md", names)
                self.assertNotIn("helper_test.lua", names)
                self.assertNotIn("unit.spec.lua", names)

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
                    "api_version": 1,
                    "min_host_version": "0.4.0-rc.1",
                    "license": "Apache-2.0",
                    "main": "index.lua",
                },
                {"LICENSE": "Apache-2.0\n", "index.lua": "return { connect = function() end }\n"},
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
                    "api_version": 1,
                    "min_host_version": "0.4.0-rc.1",
                    "license": "Apache-2.0",
                    "main": "index.lua",
                },
                {"index.lua": "return { connect = function() end }\n"},
            )
            with self.assertRaises(SystemExit):
                package_plugin(root)

    def test_rejects_non_lua_entrypoint(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_plugin(
                root,
                {
                    "id": "channel-demo",
                    "name": "Demo Channel",
                    "kind": "channel",
                    "version": "1.0.0",
                    "api_version": 1,
                    "min_host_version": "0.4.0-rc.1",
                    "license": "Apache-2.0",
                    "main": "index.lua",
                },
                {"LICENSE": "Apache-2.0\n", "index.js": "export function connect() {}\n"},
            )
            (root / "plugin.toml").write_text(
                (root / "plugin.toml").read_text(encoding="utf-8").replace("index.lua", "index.js"),
                encoding="utf-8",
            )
            with self.assertRaises(SystemExit):
                package_plugin(root)

    def test_rejects_bool_api_version(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_plugin(
                root,
                {
                    "id": "channel-demo",
                    "name": "Demo Channel",
                    "kind": "channel",
                    "version": "1.0.0",
                    "api_version": True,
                    "min_host_version": "0.4.0-rc.1",
                    "license": "Apache-2.0",
                    "main": "index.lua",
                },
                {"LICENSE": "Apache-2.0\n", "index.lua": "return { connect = function() end }\n"},
            )
            with self.assertRaises(SystemExit):
                package_plugin(root)


if __name__ == "__main__":
    unittest.main()
