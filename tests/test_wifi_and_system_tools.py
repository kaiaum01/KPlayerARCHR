import os
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "ports", "kplayer")))

import system_tools
import wifi_transfer


class WifiTransferTests(unittest.TestCase):
    def test_qr_encoder_produces_valid_square_matrix(self):
        mat = wifi_transfer.encode_qr_matrix("http://192.168.1.42:8088/?p=123456")
        self.assertGreaterEqual(len(mat), 21)
        self.assertEqual(len(mat), len(mat[0]))
        # Top-left 7x7 finder pattern must match ISO-18004 dark/light pattern
        self.assertEqual(mat[0][0], "#")
        self.assertEqual(mat[0][6], "#")
        self.assertEqual(mat[6][0], "#")
        self.assertEqual(mat[1][1], ".")
        self.assertEqual(mat[3][3], "#")

    def test_sanitize_filename_and_path_confinement(self):
        self.assertEqual(wifi_transfer.sanitize_filename("../../evil/song.mp3"), "song.mp3")
        self.assertEqual(wifi_transfer.sanitize_filename("movie.mkv"), "movie.mkv")
        self.assertEqual(wifi_transfer.sanitize_filename("canais.m3u8"), "canais.m3u8")
        self.assertEqual(wifi_transfer.sanitize_filename("estacao.pls"), "estacao.pls")
        with self.assertRaises(ValueError):
            wifi_transfer.sanitize_filename(".hidden")
        with self.assertRaises(ValueError):
            wifi_transfer.sanitize_filename("..")
        with self.assertRaises(ValueError):
            wifi_transfer.sanitize_filename("payload.sh")
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "music"
            target = wifi_transfer.safe_target_path(base, "../../nested/ok.flac")
            self.assertTrue(str(target).startswith(str(base.resolve()) + os.sep))
            self.assertEqual(target.name, "ok.flac")


class SystemToolsTests(unittest.TestCase):
    def test_diagnostics_returns_expected_fields(self):
        diag = system_tools.collect_diagnostics(Path.cwd())
        self.assertTrue(diag.get("ok"))
        for key in ("ip", "audio", "battery", "disks", "miniplayer_installed", "miniplayer_running"):
            self.assertIn(key, diag)

    def test_backup_and_restore_roundtrip_and_zipslip_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            (tmp_path / "settings.cfg").write_text("KPLAYER_SETTINGS 10\ntheme 3\n", encoding="utf-8")
            (tmp_path / "iptv_favorites.cfg").write_text("Canal 1\thttps://example.org/1.m3u8\n", encoding="utf-8")
            pl_dir = tmp_path / "playlists"
            pl_dir.mkdir(parents=True, exist_ok=True)
            (pl_dir / "mix.m3u").write_text("#EXTM3U\n/roms/bgmusic/a.mp3\n", encoding="utf-8")

            res = system_tools.create_backup(tmp_path)
            self.assertTrue(res["ok"])
            zip_path = Path(res["zip_path"])
            self.assertTrue(zip_path.is_file())
            self.assertGreaterEqual(res["files_count"], 3)

            # Modify config, then restore and confirm original returns
            (tmp_path / "settings.cfg").write_text("CORRUPT\n", encoding="utf-8")
            r_res = system_tools.restore_backup(tmp_path, zip_path)
            self.assertTrue(r_res["ok"])
            self.assertGreaterEqual(r_res["restored_count"], 3)
            self.assertIn("theme 3", (tmp_path / "settings.cfg").read_text(encoding="utf-8"))

            # Zip-slip & unlisted files must be skipped safely
            bad_zip = tmp_path / "evil.zip"
            with zipfile.ZipFile(bad_zip, "w") as zf:
                zf.writestr("../../pwned.txt", "evil")
                zf.writestr("random_unlisted.exe", "evil")
            bad_res = system_tools.restore_backup(tmp_path, bad_zip)
            self.assertEqual(bad_res.get("restored_count", 0), 0)
            self.assertFalse((tmp_path.parent / "pwned.txt").exists())


class ArchRAndDistroTests(unittest.TestCase):
    def test_system_inject_refuses_archr_without_touching_etc_or_usr(self):
        import system_inject
        from unittest import mock

        with tempfile.TemporaryDirectory() as tmp:
            fake_root = Path(tmp) / "root"
            (fake_root / "usr/bin").mkdir(parents=True)
            (fake_root / "etc").mkdir(parents=True)
            launcher = fake_root / "usr/bin/archr-launcher"
            launcher.write_text("#!/bin/sh\n", encoding="utf-8")
            os.chmod(launcher, 0o755)
            self.assertTrue(system_inject.is_archr_system(fake_root))

            plain_arch = Path(tmp) / "plain-arch"
            (plain_arch / "etc").mkdir(parents=True)
            (plain_arch / "etc/os-release").write_text('NAME="Arch Linux"\nID=arch\n', encoding="utf-8")
            with mock.patch.dict("os.environ", {"KPLAYER_CFW": "", "CFW_NAME": ""}, clear=False):
                self.assertFalse(system_inject.is_archr_system(plain_arch))
                (plain_arch / "etc/os-release").write_text('NAME="Arch R"\nID=archr\n', encoding="utf-8")
                self.assertTrue(system_inject.is_archr_system(plain_arch))

            with mock.patch.dict("os.environ", {"KPLAYER_CFW": "archr"}, clear=False):
                st = system_inject.get_status(Path(tmp))
                self.assertTrue(st["archr_native"])
                self.assertFalse(st["installed"])
                with self.assertRaises(RuntimeError):
                    system_inject.install_system_miniplayer(Path(tmp))

            gamedir = Path(tmp) / "gamedir"
            (gamedir / "midias").mkdir(parents=True)
            (gamedir / "midias/faixa.mp3").write_bytes(b"ID3" + b"\x00" * 16)
            synced = system_inject.sync_audio(gamedir)
            self.assertTrue(synced["ok"])
            self.assertFalse(synced["installed"])
            self.assertGreaterEqual(synced["tracks_count"], 1)

    def test_bg_audio_vlc_data_path_and_wifi_transfer_mplayer(self):
        import bg_audio

        with tempfile.TemporaryDirectory() as tmp:
            gdir = Path(tmp) / "kplayer"
            (gdir / "lib").mkdir(parents=True)
            (gdir / "share/vlc").mkdir(parents=True)
            env = bg_audio.build_audio_env({}, "alsa", gamedir=gdir)
            self.assertEqual(env.get("VLC_DATA_PATH"), str(gdir / "share/vlc"))

            roms = Path(tmp) / "roms"
            (roms / "bgmusic").mkdir(parents=True)
            (roms / "mplayer").mkdir(parents=True)
            cats = wifi_transfer.resolve_category_dirs(gdir, roms_roots=(roms,))
            self.assertEqual(cats["videos"], (roms / "mplayer").resolve())

    def test_distro_package_excludes_third_party_iptv_and_sets_packaged_flags(self):
        import importlib.util
        import subprocess
        from unittest import mock

        root = Path(__file__).resolve().parents[1]
        spec = importlib.util.spec_from_file_location("kp_pkg", root / "tools/package_release.py")
        assert spec and spec.loader
        pkg = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(pkg)

        with tempfile.TemporaryDirectory() as tmp:
            fake_base = Path(tmp) / "repo"
            runtime = fake_base / "ports/kplayer"
            required_files = [
                "ports/KPlayer.sh",
                "ports/images/KPlayer-image.png",
                "ports/kplayer/kplayer",
                "ports/kplayer/libkp_overlay.so",
                "ports/kplayer/kplayer.gptk",
                "ports/kplayer/cover.png",
                "ports/kplayer/intro-archr.png",
                "ports/kplayer/intro-chime.wav",
                "ports/kplayer/intro.mp4",
                "ports/kplayer/scraper/kplayer-image.png",
                "ports/kplayer/scraper/kplayer-thumb.png",
                "ports/kplayer/scraper/kplayer-marquee.png",
                "ports/kplayer/scraper/kplayer-fanart.png",
                "ports/kplayer/football_fetch.py",
                "ports/kplayer/weather_fetch.py",
                "ports/kplayer/news_fetch.py",
                "ports/kplayer/news.cfg.example",
                "ports/kplayer/file_ops.py",
                "ports/kplayer/bg_audio.py",
                "ports/kplayer/system_inject.py",
                "ports/kplayer/system_tools.py",
                "ports/kplayer/iptv_catalog.py",
                "ports/kplayer/wifi_transfer.py",
                "ports/kplayer/tuya_ctl.py",
                "ports/kplayer/pdf_ops.py",
                "ports/kplayer/7zzs",
                "ports/kplayer/updater.py",
                "ports/kplayer/golazo",
                "ports/kplayer/fonts/Interface.ttf",
                "ports/kplayer/fonts/Bold.ttf",
                "ports/kplayer/sprites/botoes.png",
                "ports/kplayer/sprites/categorias.png",
                "ports/kplayer/sprites/controles.png",
                "ports/kplayer/sprites/README.txt",
                "ports/kplayer/lib/libvlc.so.5",
                "ports/kplayer/lib/libvlccore.so.9",
                "ports/kplayer/midias/README.txt",
                "ports/kplayer/iptv/README.txt",
                "ports/kplayer/iptv_usuario/README.txt",
                "ports/kplayer/radios_usuario/README.txt",
                "ports/kplayer/radios_usuario/Radio_Ilha_107_1.pls",
                "ports/kplayer/radios_usuario/Radio Massa.pls",
                "ports/kplayer/radios_usuario/Aline FM.pls",
                "ports/kplayer/radios_usuario/Web Radio Capital da Amizade.pls",
                "ports/kplayer/radios_usuario/Amizade FM.pls",
                "ports/kplayer/radios_usuario/Abdala FM.pls",
                "ports/kplayer/radios_usuario/Ilustrada FM 102.3.pls",
                "ports/kplayer/licencas/SDL.txt",
                "ports/kplayer/lib/vlc/plugins/access/libfilesystem_plugin.so",
                "ports/kplayer/lib/vlc/plugins/access/libhttp_plugin.so",
                "ports/kplayer/lib/vlc/plugins/audio_output/libamem_plugin.so",
                "ports/kplayer/lib/vlc/plugins/video_output/libvmem_plugin.so",
                "ports/kplayer/lib/vlc/plugins/video_output/libegl_x11_plugin.so",
                "ports/kplayer/share/vlc/lua/README.txt",
                "ports/kplayer/update-repo.txt",
                "docs/INSTALL.md",
                "TERMS.md",
                "LICENSE",
            ]
            for rel in required_files:
                dst = fake_base / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                real_src = root / rel
                if real_src.is_file():
                    dst.write_bytes(real_src.read_bytes())
                else:
                    dst.write_bytes(b"stub\n")
            helper = (root / "ports/kplayer/iptv_fetch.py").read_bytes()
            (runtime / "iptv_fetch.py").write_bytes(helper)
            (runtime / "iptv_usuario/playlists.txt").write_text(
                "https://example.org/catalog/\n", encoding="utf-8"
            )

            out_zip = Path(tmp) / "distro-test.zip"
            with mock.patch.object(pkg, "BASE", fake_base):
                pkg.build_release_zip(distro=True, packaged=True, out_path=out_zip)
                std_zip = pkg.build_release_zip(distro=False, packaged=False)
                self.assertEqual(std_zip.name, f"KPlayer-v{pkg.VERSION}-ArchR.zip")
                with zipfile.ZipFile(std_zip) as portable:
                    self.assertIn("kplayer/updater.py", portable.namelist())
                    self.assertIn("kplayer/intro-archr.png", portable.namelist())
                    self.assertIn("kplayer/intro-chime.wav", portable.namelist())
                    self.assertIn("kplayer/intro.mp4", portable.namelist())
                    self.assertNotIn("kplayer/iptv_usuario/playlists.txt", portable.namelist())
                    self.assertIn("kplayer/radios_usuario/Aline FM.pls", portable.namelist())
                    catalog_module = portable.read("kplayer/iptv_catalog.py")
                distro_default = pkg.build_release_zip(distro=True, packaged=True)
                self.assertEqual(distro_default.name, f"KPlayer-v{pkg.VERSION}-ArchR-Distro.zip")
                (runtime / "lib/vlc/plugins/access/libhttp_plugin.so").unlink()
                with self.assertRaisesRegex(SystemExit, "libhttp_plugin.so"):
                    pkg.build_release_zip(out_path=Path(tmp) / "missing-plugin.zip")
            self.assertTrue(out_zip.is_file())
            with zipfile.ZipFile(out_zip, "r") as zf:
                names = set(zf.namelist())
                self.assertIn("kplayer/packaged", names)
                self.assertIn("kplayer/distro-edition", names)
                self.assertIn("kplayer/intro-archr.png", names)
                self.assertIn("kplayer/intro-chime.wav", names)
                self.assertIn("kplayer/intro.mp4", names)
                self.assertNotIn("kplayer/update-repo.txt", names)
                self.assertNotIn("kplayer/updater.py", names)
                self.assertNotIn("kplayer/iptv_usuario/playlists.txt", names)
                self.assertNotIn("kplayer/iptv_catalog.py", names)
                self.assertFalse(any(name.endswith(".pls") for name in names))
                self.assertIn("kplayer/lib/vlc/plugins/access/libfilesystem_plugin.so", names)
                self.assertNotIn("kplayer/lib/vlc/plugins/video_output/libegl_x11_plugin.so", names)
                self.assertIn("kplayer/share/vlc/lua/README.txt", names)
                self.assertEqual(zf.read("kplayer/iptv_fetch.py"), helper)
                user_iptv = helper.decode("utf-8")
                self.assertNotIn("pornhub", user_iptv)
                self.assertNotIn("xvideos", user_iptv)

                # Exercise user playlists and direct links with the packaged helper.
                work = Path(tmp) / "work"
                (work / "iptv_usuario").mkdir(parents=True)
                (work / "iptv_usuario/meus.m3u").write_text(
                    '#EXTM3U\n#EXTINF:-1 group-title="Abertos",Canal Local\nhttps://example.org/stream.m3u8\n',
                    encoding="utf-8",
                )
                helper_path = work / "iptv_fetch.py"
                helper_path.write_text(user_iptv, encoding="utf-8")
                cats_out = work / "cats.tsv"
                items_out = work / "items.m3u8"
                subprocess.run([sys.executable, str(helper_path), "categories", "usuario", str(cats_out)], cwd=work, check=True)
                self.assertIn("all\tTodos os canais\t1", cats_out.read_text(encoding="utf-8"))
                self.assertIn("grp:Abertos\tAbertos\t1", cats_out.read_text(encoding="utf-8"))
                subprocess.run([sys.executable, str(helper_path), "list", "usuario", "grp:Abertos", str(items_out)], cwd=work, check=True)
                self.assertIn("Canal Local", items_out.read_text(encoding="utf-8"))
                url = "https://example.org/radio.mp3"
                for command in ("user-add-url", "user-del-url"):
                    subprocess.run([sys.executable, str(helper_path), command, url], cwd=work, check=True)
                    stored = (work / "iptv_usuario/playlists.txt").read_text(encoding="utf-8")
                    self.assertEqual(url in stored, command == "user-add-url")

                import hashlib

                (work / "iptv_catalog.py").write_bytes(catalog_module)
                (work / "iptv_usuario/playlists.txt").write_text(
                    "https://live.example.org/\nhttps://movies.example.org/\n",
                    encoding="utf-8",
                )
                cache = work / "iptv/.cache"
                cache.mkdir(parents=True, exist_ok=True)
                fixtures = {
                    "https://live.example.org/catalogo.txt": "canal: Canal teste\nfonte: https://example.org/live.m3u8\n",
                    "https://movies.example.org/indice.txt": "base: CDN https://example.org/vod/\nA\t1\t0\n",
                    "https://movies.example.org/filmes-A.txt": "Aventura\tdub=CDN:aventura\n",
                }
                for endpoint, content in fixtures.items():
                    key = hashlib.sha1(endpoint.encode()).hexdigest()[:16]
                    (cache / f"catalog_{key}.txt").write_text(content, encoding="utf-8")
                for endpoint in ("https://live.example.org/", "https://movies.example.org/"):
                    key = hashlib.sha1(endpoint.encode()).hexdigest()[:16]
                    (cache / f"user_{key}.m3u").write_text("<html></html>", encoding="utf-8")
                key = hashlib.sha1(b"https://live.example.org/indice.txt").hexdigest()[:16]
                (cache / f"catalog_{key}.txt").write_text("<html></html>", encoding="utf-8")
                subprocess.run(
                    [sys.executable, str(helper_path), "list", "usuario", "all", str(items_out)],
                    cwd=work, check=True,
                )
                items = items_out.read_text(encoding="utf-8")
                self.assertIn("Canal teste\nhttps://example.org/live.m3u8", items)
                self.assertIn("Aventura\nhttps://example.org/vod/aventura.mp4", items)


if __name__ == "__main__":
    unittest.main()
