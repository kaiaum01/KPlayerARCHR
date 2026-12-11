#!/usr/bin/env python3
"""Tests verifying stable KPlayer.sh launcher restoration, v0.0.2 Arch R native port handoff + system guard, and never touching gamelist.xml."""
from pathlib import Path
import importlib.util
import tempfile
import unittest

BASE = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("kp_updater", BASE / "ports/kplayer/updater.py")
assert SPEC and SPEC.loader
updater = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(updater)


class UpdaterLauncherTest(unittest.TestCase):
    def test_kplayer_sh_supports_bg_audio_handoff_and_archr_guard(self) -> None:
        sh = (BASE / "ports/KPlayer.sh").read_text(encoding="utf-8")
        self.assertIn(f'KPLAYER_VERSION="{updater.CURRENT_FALLBACK}"', sh)
        self.assertIn('"$result" -eq 43', sh)
        self.assertNotIn('"$result" -eq 44', sh)
        self.assertIn("bg_audio.py", sh)
        self.assertIn("pdf_ops.py", sh)
        self.assertIn('KPLAYER_DISABLE_OVERLAY="1"', sh)
        self.assertIn("/dev/shm/kplayer-main.lock", sh)
        self.assertTrue((BASE / "ports/kplayer/bg_audio.py").is_file())
        self.assertTrue((BASE / "ports/kplayer/pdf_ops.py").is_file())
        self.assertTrue((BASE / "ports/kplayer/system_inject.py").is_file())
        self.assertIn("kplayer/tuya_user.txt", updater.PRESERVE_PREFIXES)
        self.assertIn("kplayer/tuya_session.json", updater.PRESERVE_PREFIXES)
        self.assertNotIn("kplayer/tuya.cfg", updater.PRESERVE_PREFIXES)
        self.assertNotIn("kplayer/tuya_devices.json", updater.PRESERVE_PREFIXES)

    def test_restores_stable_kplayer_sh_cleans_versioned_leftovers_and_never_touches_xml(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ports = Path(tmp) / "ports"
            gamedir = ports / "kplayer"
            gamedir.mkdir(parents=True)

            # Simulate an old versioned launcher left alongside KPlayer.sh
            broken_sh = ports / "KPlayer v0.0.0.sh"
            broken_sh.write_text(
                '#!/bin/bash\n# KPlayer v0.0.0 - Legacy\nKPLAYER_VERSION="0.0.0"\necho old\n',
                encoding="utf-8",
            )
            # Bundled fresh template from the v0.0.2 Arch R package
            tmpl = gamedir / "KPlayer.sh.tmpl"
            tmpl.write_text(
                '#!/bin/bash\n# KPlayer ARCH R v0.0.2 - Arch R / Wayland / PipeWire / PortMaster\nKPLAYER_VERSION="0.0.2"\nexec bash "$script_dir/KPlayer.sh"\n',
                encoding="utf-8",
            )

            existing_xml = '<?xml version="1.0"?>\n<gameList><game><name>Celeste</name></game></gameList>\n'
            gamelist = ports / "gamelist.xml"
            gamelist.write_text(existing_xml, encoding="utf-8")

            res = updater.ensure_stable_launcher(ports, gamedir, "0.0.2")
            self.assertIsNotNone(res)

            stable_sh = ports / "KPlayer.sh"
            self.assertTrue(stable_sh.is_file())
            self.assertFalse(broken_sh.exists())

            sh_text = stable_sh.read_text(encoding="utf-8")
            self.assertIn('KPLAYER_VERSION="0.0.2"', sh_text)
            self.assertIn("# KPlayer ARCH R v0.0.2", sh_text)
            self.assertIn('exec bash "$script_dir/KPlayer.sh"', sh_text)

            # Confirm gamelist.xml is 100% untouched byte-for-byte
            self.assertEqual(gamelist.read_text(encoding="utf-8"), existing_xml)
            self.assertFalse((gamedir / "gamelist.xml").exists())

    def test_same_version_update_requires_force_and_preserves_user_data(self) -> None:
        import hashlib
        import io
        import zipfile
        from unittest import mock

        with tempfile.TemporaryDirectory() as tmp:
            ports = Path(tmp) / "ports"
            gamedir = ports / "kplayer"
            gamedir.mkdir(parents=True)
            (gamedir / "installed-version.txt").write_text("0.0.2\n", encoding="utf-8")
            (gamedir / "favorites.txt").write_text("fav-track\n", encoding="utf-8")
            (gamedir / "news.cfg").write_text("api_key=local-test\n", encoding="utf-8")

            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w") as zf:
                zf.writestr("KPlayer.sh", '#!/bin/bash\n# KPlayer ARCH R v0.0.2\nKPLAYER_VERSION="0.0.2"\n')
                zf.writestr("kplayer/changelog.txt", "KPlayer ARCH R v0.0.2 test\n")
                zf.writestr("kplayer/favorites.txt", "SHOULD-NOT-OVERWRITE\n")
                zf.writestr("kplayer/news.cfg", "SHOULD-NOT-OVERWRITE\n")
            zip_bytes = buf.getvalue()
            zip_sha = hashlib.sha256(zip_bytes).hexdigest()

            fake_info = {
                "currentVersion": "0.0.2",
                "latestVersion": "0.0.2",
                "nextExpectedVersion": "0.0.3",
                "updateAvailable": False,
                "repository": "Douglas1590/KPlayer-ARCH-R-",
                "branch": "main",
                "source": "github",
                "error": "",
                "notes": ["Reinstall test"],
                "r36s": {
                    "filename": "KPlayer-v0.0.2-ArchR.zip",
                    "path": "updates/v0.0.2/KPlayer-v0.0.2-ArchR.zip",
                    "url": "https://raw.githubusercontent.com/Douglas1590/KPlayer-ARCH-R-/main/updates/v0.0.2/KPlayer-v0.0.2-ArchR.zip",
                    "sha256": zip_sha,
                },
            }

            class _FakeResp(io.BytesIO):
                def __init__(self, data: bytes) -> None:
                    super().__init__(data)
                    self.headers = {"Content-Length": str(len(data))}

                def __enter__(self) -> "_FakeResp":
                    return self

                def __exit__(self, *args: object) -> None:
                    self.close()

            with mock.patch.object(updater, "check_update", return_value=fake_info):
                # Without --force, same version exits cleanly (0) without overwriting
                rc_no_force = updater.apply_update(gamedir, force=False)
                self.assertEqual(rc_no_force, 0)
                self.assertFalse((gamedir / "changelog.txt").exists())

                # With --force, same version reinstalls (returns 42) and preserves user files
                with mock.patch.object(updater, "urlopen_with_retry", return_value=_FakeResp(zip_bytes)):
                    rc_force = updater.apply_update(gamedir, force=True)
                self.assertEqual(rc_force, 42)
                self.assertEqual((gamedir / "changelog.txt").read_text(encoding="utf-8"), "KPlayer ARCH R v0.0.2 test\n")
                self.assertEqual((gamedir / "favorites.txt").read_text(encoding="utf-8"), "fav-track\n")
                self.assertEqual((gamedir / "news.cfg").read_text(encoding="utf-8"), "api_key=local-test\n")

    def test_archr_support_in_launcher_and_system_inject(self) -> None:
        sh = (BASE / "ports/KPlayer.sh").read_text(encoding="utf-8")
        self.assertIn("/storage/roms/ports/PortMaster", sh)
        self.assertIn("mod_ArchR.txt", sh)
        self.assertIn('export KPLAYER_CFW="archr"', sh)
        self.assertIn("/usr/lib/vlc/plugins", sh)
        self.assertIn("/usr/lib/compat", sh)
        self.assertIn("KPLAYER_AOUT", sh)
        self.assertIn("WAYLAND_DISPLAY", sh)
        self.assertIn("pm_platform_helper", sh)
        self.assertIn("pm_finish", sh)
        self.assertIn("/var/run/0-runtime-dir/pulse/native", sh)
        self.assertIn("libamem_plugin.so", sh)

        sys_inj = (BASE / "ports/kplayer/system_inject.py").read_text(encoding="utf-8")
        self.assertIn("archr-launcher", sys_inj)
        self.assertIn("/etc/ld.so.preload", sys_inj)
        self.assertIn("install_system_miniplayer", sys_inj)
        self.assertIn("bg_audio.py", sys_inj)

        vlc_sh = (BASE / "tools/build_libvlc_arm64.sh").read_text(encoding="utf-8")
        self.assertIn("libvmem_plugin.so", vlc_sh)
        self.assertIn("libamem_plugin.so", vlc_sh)
        self.assertIn("--disable-wayland", vlc_sh)
        self.assertIn("--disable-gles2", vlc_sh)

        pkg = (BASE / "tools/package_release.py").read_text(encoding="utf-8")
        self.assertIn("FORBIDDEN_ARCHR_LIB_PREFIXES", pkg)
        self.assertIn("vlc_plugins_dir", pkg)
        self.assertIn("Arch R", pkg)

    def test_archr_wayland_vlc_data_path_and_updater_disable(self) -> None:
        from unittest import mock

        sh = (BASE / "ports/KPlayer.sh").read_text(encoding="utf-8")
        self.assertIn("VLC_DATA_PATH", sh)
        self.assertIn("$GAMEDIR/share/vlc", sh)
        self.assertIn('export SDL_VIDEODRIVER="wayland"', sh)

        beta_sh = (BASE / "ports/KPlayer (Beta).sh").read_text(encoding="utf-8")
        self.assertIn('export SDL_VIDEODRIVER="wayland"', beta_sh)
        self.assertIn("VLC_DATA_PATH", beta_sh)
        self.assertIn('export KPLAYER_CFW="archr"', beta_sh)

        with tempfile.TemporaryDirectory() as tmp:
            gamedir = Path(tmp) / "kplayer"
            gamedir.mkdir(parents=True)
            (gamedir / "installed-version.txt").write_text("0.0.2\n", encoding="utf-8")

            with mock.patch.dict("os.environ", {"KPLAYER_DISABLE_UPDATER": "1"}, clear=False):
                self.assertTrue(updater.is_updater_disabled(gamedir))
                info = updater.check_update(gamedir)
                self.assertFalse(info["updateAvailable"])
                self.assertTrue(info["disabled"])
                self.assertEqual(info["source"], "system")
                self.assertEqual(info["error"], "Atualizado pelo sistema")
                self.assertIn("Gerenciado pelo repositório do sistema.", info["notes"])
                self.assertEqual(updater.apply_update(gamedir, force=True), 0)

            (gamedir / "packaged").write_text("1\n", encoding="utf-8")
            with mock.patch.dict("os.environ", {}, clear=False):
                import os
                os.environ.pop("KPLAYER_DISABLE_UPDATER", None)
                self.assertTrue(updater.is_updater_disabled(gamedir))
                tsv_path = Path(tmp) / "check.tsv"
                updater.write_check_tsv(updater.check_update(gamedir), tsv_path)
                tsv = tsv_path.read_text(encoding="utf-8")
                self.assertIn("Atualizado pelo sistema", tsv)


if __name__ == "__main__":
    unittest.main()
