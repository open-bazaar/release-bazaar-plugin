import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from scripts.package import package_plugin


class PackagePluginTests(unittest.TestCase):
    def _write_plugin(self, root: Path, manifest=None, files=None, extra="") -> None:
        if manifest is None:
            manifest = {"name": "demo", "kind": "channel", "version": "1.0.0", "main": "main.lua"}
        if files is None:
            files = {"main.lua": "return {}\n"}
        lines = "".join(f"{key} = {json.dumps(value)}\n" for key, value in manifest.items())
        (root / "plugin.toml").write_text(lines + extra, encoding="utf-8")
        for rel, content in files.items():
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")

    def test_packages_harness_prerelease_deterministically(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_plugin(
                root,
                {"name": "harness-demo", "kind": "harness", "version": "0.4.0-rc.1", "main": "index.lua"},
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
            self.assertEqual(out["plugin-id"], "harness-demo")
            self.assertEqual(out["prerelease"], "true")
            raw = Path(out["zip-path"]).read_bytes()
            with zipfile.ZipFile(out["zip-path"]) as zf:
                self.assertEqual(zf.namelist(), ["LICENSE", "index.lua", "plugin.toml"])
            self.assertEqual(Path(out["checksums-path"]).read_text(), f"{out['sha256']}  plugin.zip\n")
            again = package_plugin(root)
            self.assertEqual(Path(again["zip-path"]).read_bytes(), raw)

    def test_packages_current_kinds_with_catalogs(self) -> None:
        for kind in ("channel", "harness", "starlink", "locale"):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                manifest = {"name": "x", "kind": kind, "version": "1.0.0"}
                files = {"locales/en.json": '{"hello":"Hello"}'}
                if kind != "locale":
                    manifest["main"] = "main.lua"
                    files["main.lua"] = "return {}\n"
                self._write_plugin(root, manifest, files, '[locales]\nen = "locales/en.json"\n')
                out = package_plugin(root)
                self.assertEqual(out["plugin-id"], "x")
                self.assertEqual(out["kind"], kind)
                with zipfile.ZipFile(out["zip-path"]) as zf:
                    self.assertEqual(set(zf.namelist()), {"plugin.toml", *files})

    def test_rejects_tag_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write_plugin(root)
            with self.assertRaises(SystemExit):
                package_plugin(root, input_tag="v1.0.1")

    def test_numeric_prerelease_identifiers(self) -> None:
        for version, valid in (("1.0.0-01", False), ("1.0.0-rc.01", False),
                               ("1.0.0-rc.0", True), ("1.0.0-0alpha", True), ("1.0.0+001", True)):
            with self.subTest(version=version), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                self._write_plugin(root, {"name": "demo", "kind": "channel", "version": version, "main": "main.lua"})
                if valid:
                    self.assertEqual(package_plugin(root)["version"], version)
                else:
                    with self.assertRaises(SystemExit):
                        package_plugin(root)

    def test_rejects_obsolete_schema(self) -> None:
        for field, value in (("id", "demo"), ("api_version", 1), ("min_host_version", "0.4.0"), ("license", "MIT")):
            with self.subTest(field=field), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                self._write_plugin(root, extra=f"{field} = {json.dumps(value)}\n")
                with self.assertRaises(SystemExit):
                    package_plugin(root)
        for kind in ("bridge", "config-source", "db-resolver", "theme", "auth", "extension", "relay"):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                self._write_plugin(root, {"name": "demo", "kind": kind, "version": "1.0.0", "main": "main.lua"})
                with self.assertRaises(SystemExit):
                    package_plugin(root)

    def test_rejects_invalid_entrypoint(self) -> None:
        for main in ("", "missing.lua", "index.js"):
            with self.subTest(main=main), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                self._write_plugin(root, {"name": "demo", "kind": "channel", "version": "1.0.0", "main": main})
                with self.assertRaises(SystemExit):
                    package_plugin(root)

    def test_rejects_invalid_locale_package(self) -> None:
        catalog = '[locales]\nen = "en.json"\n'
        for extra in (
            "",
            'main = "main.lua"\n' + catalog,
            catalog + '[options.token]\ntype = "string"\n',
            catalog + '[permissions]\nnetwork = ["example.com"]\n',
            '[locales]\nen = "missing.json"\n',
            '[locales]\nen = "README.md"\n',
            '[locales]\nen = "tests/en.json"\n',
        ):
            with self.subTest(extra=extra), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                self._write_plugin(
                    root,
                    {"name": "demo", "kind": "locale", "version": "1.0.0"},
                    {"en.json": "{}", "tests/en.json": "{}"},
                    extra,
                )
                with self.assertRaises(SystemExit):
                    package_plugin(root)


if __name__ == "__main__":
    unittest.main()
