#!/usr/bin/env python3
"""Tests for check-manifest-icon.py.

Patch the gate repository root and manifest set to a temporary fixture holding all
five manifests and a generated icon, and drive the failure and success paths
offline with the standard library. Every image fixture is built at run time; no
binary fixture file is tracked. OSError paths are driven by unittest.mock, not by
chmod; a mock of a descriptor call is scoped to the descriptors opened for either
the icon or the manifests, so it cannot fire on the wrong file.

The fixture's Agent Plugins manifest maps the generated icon through both required
interface icon keys, as the tracked cleanlanguage/plugin.json does, so every pass
case also checks those 2 fields. It carries neither of the 2 other interface icon
keys, logoDark and composerIconDark, so every pass case also shows that they are
not required; the cases that set them say so.

CL_icon.png is a 512 x 512 RGBA rendering of CL_icon.svg, a byte copy of
site/assets/baseline/logos/cleanlanguage.svg (sha256
285c37c1d77bc24206e31c3eb99837a79ba79f6c16b4ccbd7470f1fbfc58f985). It is made by
the renderer icon-renderer-rp3.py (sha256
c9cb38b438919174b7f11321e0e36723f9ad49250818e9c258f7366ada3f1a1e) with
`python3 -I icon-renderer-rp3.py CL_icon.png`, on Python 3.14.4, Pillow 12.1.1
and zlib 1.3.1, and gives sha256
91dfdb39223050035fd6ffe5fd2ffd66d48c3eab5b0f850c001ae369cb82a03e. Another Pillow
or zlib version can give other bytes.
"""
from __future__ import annotations

import contextlib
import errno
import importlib.util
import io
import json
import os
import shutil
import signal
import struct
import sys
import tempfile
import unittest
import zlib
from pathlib import Path
from unittest import mock

MODULE_PATH = Path(__file__).resolve().parent / "check-manifest-icon.py"
spec = importlib.util.spec_from_file_location("check_manifest_icon", MODULE_PATH)
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)

REAL_ICON = Path(__file__).resolve().parent.parent / "cleanlanguage" / "assets" / "CL_icon.png"
REAL_AGENT = Path(__file__).resolve().parent.parent / "cleanlanguage" / "plugin.json"

CLAUDE = "cleanlanguage/.claude-plugin/plugin.json"
AGENT = "cleanlanguage/plugin.json"
MARKET = ".claude-plugin/marketplace.json"
HOOKS = "plugin/aiqt-guardrails-hooks/.claude-plugin/plugin.json"
MANIFESTS = (
    MARKET,
    CLAUDE,
    AGENT,
    "plugin/.claude-plugin/marketplace.json",
    HOOKS,
)
# The interface icon fields of the Agent Plugins manifest, as the gate names them.
LOGO = "extensions.com.openai.interface.logo"
COMPOSER = "extensions.com.openai.interface.composerIcon"
LOGO_DARK = "extensions.com.openai.interface.logoDark"
COMPOSER_DARK = "extensions.com.openai.interface.composerIconDark"
# Each interface icon key with its field: the 2 that are required, then the 2 that
# are checked only when present.
INTERFACE_KEYS = (
    ("logo", LOGO),
    ("composerIcon", COMPOSER),
    ("logoDark", LOGO_DARK),
    ("composerIconDark", COMPOSER_DARK),
)
# The whole refusal of a manifest in a .codex-plugin directory, after its path.
COMPATIBILITY_REFUSAL = (
    " lies in a .codex-plugin directory; this gate refuses every manifest there and "
    "does not read it, so keep OpenAI settings in the root plugin.json\n"
)
# The whole refusal of a symlink to a directory, after its path.
LINK_REFUSAL = (
    " is a symlink, which the tree walk does not follow; a manifest behind it would "
    "not be seen, so remove the link\n"
)


def agent_manifest(interface) -> dict:
    """An Agent Plugins manifest whose extensions["com.openai"].interface is interface."""
    return {"name": "cleanlanguage", "extensions": {"com.openai": {"interface": interface}}}


class StalledOpen(Exception):
    """Raised by the alarm handler when an open blocks; deliberately not an OSError."""


def png_chunk(chunk_type: bytes, payload: bytes, corrupt: bool = False) -> bytes:
    crc = zlib.crc32(chunk_type + payload)
    if corrupt:
        crc ^= 1
    return struct.pack(">I", len(payload)) + chunk_type + payload + struct.pack(">I", crc)


def ihdr_payload(width, height, depth=8, colour=6, interlace=0) -> bytes:
    return struct.pack(">IIBBBBB", width, height, depth, colour, 0, 0, interlace)


IDAT = png_chunk(b"IDAT", zlib.compress(b""))
IEND = png_chunk(b"IEND", b"")


def png_from(*chunks) -> bytes:
    """The PNG signature followed by the given complete chunks, in order."""
    return gate.PNG_SIGNATURE + b"".join(chunks)


def make_png(
    width,
    height,
    depth=8,
    colour=6,
    interlace=0,
    before_idat=(),
    with_idat=True,
    with_iend=True,
    trailing=b"",
    corrupt_crc_of=None,
    first_chunk=None,
    ihdr_length=13,
):
    """A complete PNG: signature, IHDR, extra chunks, one IDAT, IEND, trailing bytes."""
    ihdr = ihdr_payload(width, height, depth, colour, interlace)
    ihdr = (ihdr + bytes(16))[:ihdr_length]
    out = gate.PNG_SIGNATURE
    if first_chunk is not None:
        out += png_chunk(*first_chunk)
    out += png_chunk(b"IHDR", ihdr, corrupt_crc_of == b"IHDR")
    for chunk_type, payload in before_idat:
        out += png_chunk(chunk_type, payload, corrupt_crc_of == chunk_type)
    if with_idat:
        out += png_chunk(b"IDAT", zlib.compress(b""), corrupt_crc_of == b"IDAT")
    if with_iend:
        out += png_chunk(b"IEND", b"", corrupt_crc_of == b"IEND")
    return out + trailing


def padded_png(total: int) -> bytes:
    """A 512 x 512 PNG padded by one private ancillary chunk to exactly total bytes."""
    base = len(make_png(512, 512))
    return make_png(512, 512, before_idat=((b"prVt", bytes(total - base - 12)),))


def jpeg_segment(marker: int, payload: bytes) -> bytes:
    return bytes([0xFF, marker]) + struct.pack(">H", len(payload) + 2) + payload


def frame_payload(width, height, components=3, precision=8, identifiers=None) -> bytes:
    if identifiers is None:
        identifiers = range(1, components + 1)
    table = b"".join(bytes([identifier, 0x11, 0]) for identifier in identifiers)
    return struct.pack(">BHHB", precision, height, width, components) + table


SOS = jpeg_segment(0xDA, bytes([1, 1, 0, 0, 63, 0]))
SOI = b"\xff\xd8"


def table_jpeg(sof, tables):
    """SOI, a 3-component frame header, a scan with the given table bytes, EOI.

    The scan names components 1 onward, one per table selector byte (DC table in
    the high four bits, AC table in the low four bits).
    """
    entries = b"".join(bytes([index + 1, value]) for index, value in enumerate(tables))
    scan = jpeg_segment(0xDA, bytes([len(tables)]) + entries + bytes([0, 63, 0]))
    return SOI + jpeg_segment(sof, frame_payload(512, 512)) + scan + b"\x00\xff\xd9"


def make_jpeg(width, height, sof=0xC0, pre=(), components=3, fill=b"", with_sos=True,
              with_eoi=True, precision=8):
    """SOI, pre-segments (raw bytes), fill bytes, a frame header, a minimal SOS, EOI."""
    out = SOI + b"".join(pre) + fill + jpeg_segment(
        sof, frame_payload(width, height, components, precision)
    )
    if with_sos:
        out += SOS + b"\x00\x01\x02"
    if with_eoi:
        out += b"\xff\xd9"
    return out


class ManifestIconTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self._saved = (gate.REPO_ROOT, gate.MANIFESTS, gate.REQUIRED_ICON_MANIFESTS,
                       gate.REQUIRED_INTERFACE_ICON_MANIFESTS)
        gate.REPO_ROOT = self.root
        gate.MANIFESTS = MANIFESTS
        gate.REQUIRED_ICON_MANIFESTS = (CLAUDE,)
        gate.REQUIRED_INTERFACE_ICON_MANIFESTS = (AGENT,)
        for rel in MANIFESTS:
            (self.root / rel).parent.mkdir(parents=True, exist_ok=True)
        self.write_json(MARKET, {"name": "m", "plugins": [{"name": "cleanlanguage"}]})
        self.write_json("plugin/.claude-plugin/marketplace.json", {"name": "p", "plugins": []})
        self.write_json(AGENT, agent_manifest(
            {"logo": "./assets/CL_icon.png", "composerIcon": "./assets/CL_icon.png"}
        ))
        self.write_json(HOOKS, {"name": "hooks"})
        self.claude = {
            "name": "cleanlanguage",
            "version": "1.0.14",
            "icon": "./assets/CL_icon.png",
            "skills": ["./skills/cleanlanguage"],
        }
        self.write_json(CLAUDE, self.claude)
        self.assets = self.root / "cleanlanguage" / "assets"
        self.assets.mkdir()
        (self.assets / "CL_icon.png").write_bytes(make_png(512, 512))

    def tearDown(self):
        (gate.REPO_ROOT, gate.MANIFESTS, gate.REQUIRED_ICON_MANIFESTS,
         gate.REQUIRED_INTERFACE_ICON_MANIFESTS) = self._saved
        self._tmp.cleanup()

    def write_json(self, rel, data):
        (self.root / rel).write_text(json.dumps(data), encoding="utf-8")

    def set_icon(self, name, data, value=None):
        (self.assets / name).write_bytes(data)
        self.claude["icon"] = value if value is not None else f"./assets/{name}"
        self.write_json(CLAUDE, self.claude)

    def set_icon_value(self, value):
        self.claude["icon"] = value
        self.write_json(CLAUDE, self.claude)

    def expect_exit(self, code, needle):
        err = io.StringIO()
        out = io.StringIO()
        with self.assertRaises(SystemExit) as caught, contextlib.redirect_stderr(err), contextlib.redirect_stdout(out):
            gate.main()
        self.assertEqual(caught.exception.code, code, err.getvalue())
        self.assertIn(needle, err.getvalue())
        return err.getvalue()

    def expect_image_error(self, name, image_format, reason):
        """Expect exit 1 whose whole stderr is the parse refusal of icon name for reason."""
        err = self.expect_exit(1, reason)
        icon = "./assets/" + name
        self.assertEqual(
            err,
            f"check-manifest-icon: {CLAUDE} field icon: icon file {icon!r} is not a "
            f"parseable {image_format}: {reason}\n",
        )

    def resolve_raising(self, target, error):
        """Patch Path.resolve to raise error for the path target only."""
        real_resolve = Path.resolve

        def fake_resolve(path, *args, **kwargs):
            if path == target:
                raise error
            return real_resolve(path, *args, **kwargs)

        return mock.patch.object(gate.Path, "resolve", autospec=True, side_effect=fake_resolve)

    def expect_pass(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(gate.main(), 0)
        return out.getvalue()

    def run_check_icon(self, base, repo_root=None, icon="./assets/CL_icon.png"):
        """Call check_icon directly; return (exit code, stderr) or (0, stdout)."""
        err = io.StringIO()
        out = io.StringIO()
        if repo_root is None:
            repo_root = self.root.resolve()
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(out):
            try:
                gate.check_icon(CLAUDE, "icon", icon, base, repo_root)
            except SystemExit as caught:
                return caught.code, err.getvalue()
        return 0, out.getvalue()

    @contextlib.contextmanager
    def scoped_io(self, manifests=False, open_error=None, fstat_result=None,
                  fstat_error=None, read_result=None, read_error=None, read_sizes=None,
                  read_budget=None):
        """Mock os.open, os.fstat and os.read for the icon only, or for manifests only.

        Yields the list of scoped paths whose open was attempted, so a test can show
        the mock reached the file it targets. When read_sizes is a list, every scoped
        read returns a full block of the size it asks for and appends that size, so
        the file never ends; with read_budget as well, the file ends after
        read_budget bytes, each read returning at most what remains. More than
        10000 scoped reads of any kind raise
        RuntimeError, so an unbounded read loop fails the test instead of hanging it.
        """
        real_open, real_fstat, real_read = os.open, os.fstat, os.read
        attempts = []
        scoped_fds = set()

        def in_scope(path):
            return (Path(os.fsdecode(path)).suffix == ".json") == manifests

        def fake_open(path, flags, *args, **kwargs):
            if not in_scope(path):
                return real_open(path, flags, *args, **kwargs)
            attempts.append(Path(os.fsdecode(path)))
            if open_error is not None:
                raise open_error
            fd = real_open(path, flags, *args, **kwargs)
            scoped_fds.add(fd)
            return fd

        def fake_fstat(fd, *args, **kwargs):
            if fd in scoped_fds:
                if fstat_error is not None:
                    raise fstat_error
                if fstat_result is not None:
                    return fstat_result
            return real_fstat(fd, *args, **kwargs)

        reads = []
        delivered = [0]

        def fake_read(fd, count):
            if fd in scoped_fds:
                reads.append(count)
                if len(reads) > 10000:
                    raise RuntimeError("a scoped read loop is unbounded")
                if read_error is not None:
                    raise read_error
                if read_result is not None:
                    return read_result
                if read_sizes is not None:
                    read_sizes.append(count)
                    if read_budget is not None:
                        count = min(count, read_budget - delivered[0])
                        delivered[0] += count
                    return bytes(count)
            return real_read(fd, count)

        with mock.patch.object(gate.os, "open", side_effect=fake_open), \
                mock.patch.object(gate.os, "fstat", side_effect=fake_fstat), \
                mock.patch.object(gate.os, "read", side_effect=fake_read):
            yield attempts

    # Pass cases.

    def test_repository_icon_passes(self):
        self.set_icon("CL_icon.png", REAL_ICON.read_bytes())
        self.assertIn("512 x 512 pixels, 41795 bytes", self.expect_pass())

    def test_png_512_passes(self):
        out = self.expect_pass()
        self.assertIn(
            f"{CLAUDE} field icon: " + repr("./assets/CL_icon.png") + " is a PNG of 512 x 512 pixels", out
        )

    def test_png_2048_passes(self):
        self.set_icon("CL_icon.png", make_png(2048, 2048))
        self.assertIn("2048 x 2048", self.expect_pass())

    def test_png_ancillary_and_private_chunks_pass(self):
        extra = (
            (b"tEXt", b"Comment\x00hello"),
            (b"iTXt", b"XML:com.adobe.xmp\x00\x00\x00\x00\x00<x/>"),
            (b"pHYs", bytes(9)),
            (b"mkBF", b"\xff\xc0\x00\x11 private"),
            (b"zTXt", b"Comment\x00\x00" + zlib.compress(b"z")),
        )
        self.set_icon("CL_icon.png", make_png(512, 512, before_idat=extra))
        self.assertIn("512 x 512", self.expect_pass())

    def test_interlaced_png_passes(self):
        self.set_icon("CL_icon.png", make_png(512, 512, interlace=1))
        self.expect_pass()

    def test_jpeg_baseline_passes(self):
        self.set_icon("icon.jpg", make_jpeg(512, 512))
        self.assertIn("is a JPEG of 512 x 512 pixels", self.expect_pass())

    def test_jpeg_progressive_1024_passes(self):
        self.set_icon("icon.jpeg", make_jpeg(1024, 1024, sof=0xC2))
        self.assertIn("is a JPEG of 1024 x 1024 pixels", self.expect_pass())

    def test_jpeg_skips_segments_by_length(self):
        exif_thumbnail_sof = b"\xff\xc0\x00\x11\x08\x00\x64\x00\x64\x03" + bytes(9)
        pre = (
            jpeg_segment(0xE0, b"JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00"),
            jpeg_segment(0xE1, b"Exif\x00\x00" + exif_thumbnail_sof),
            jpeg_segment(0xEE, b"Adobe\x00\x64\x00\x00\x00\x00\x01"),
            jpeg_segment(0xDB, bytes(65)),
            jpeg_segment(0xC4, bytes(17) + bytes(4)),
        )
        self.set_icon("icon.jpg", make_jpeg(512, 512, pre=pre))
        self.assertIn("is a JPEG of 512 x 512 pixels", self.expect_pass())

    def test_jpeg_fill_bytes_and_rst_before_sof_pass(self):
        rst = b"".join(bytes([0xFF, marker]) for marker in range(0xD0, 0xD8))
        pre = (jpeg_segment(0xE0, b"JFIF\x00"), b"\xff\xff\xff\xd0", b"\xff\x01", rst)
        self.set_icon("icon.jpg", make_jpeg(512, 512, pre=pre, fill=b"\xff\xff"))
        self.expect_pass()

    def test_jpeg_named_jpg_and_png_named_png_pass(self):
        for name, data in (
            ("a.jpg", make_jpeg(512, 512)),
            ("b.JPEG", make_jpeg(512, 512)),
            ("c.png", make_png(512, 512)),
            ("d.PNG", make_png(512, 512)),
        ):
            with self.subTest(name=name):
                self.set_icon(name, data)
                self.expect_pass()

    def test_size_just_under_limit_passes(self):
        self.set_icon("CL_icon.png", padded_png(gate.MAX_ICON_BYTES - 1))
        self.assertIn(f"{gate.MAX_ICON_BYTES - 1} bytes", self.expect_pass())

    def test_bom_manifest_passes(self):
        (self.root / CLAUDE).write_bytes(b"\xef\xbb\xbf" + json.dumps(self.claude).encode("utf-8"))
        self.expect_pass()

    def test_other_manifests_without_icon_pass(self):
        # One line for each field checked: the Claude manifest icon and the 2
        # interface icon keys of the Agent Plugins manifest, in manifest order.
        lines = self.expect_pass().strip().splitlines()
        self.assertEqual(len(lines), 3)
        for line, (rel, field) in zip(lines, ((CLAUDE, "icon"), (AGENT, LOGO), (AGENT, COMPOSER))):
            self.assertTrue(
                line.startswith(
                    f"check-manifest-icon: {rel} field {field}: " + repr("./assets/CL_icon.png")
                    + " is a PNG of 512 x 512 pixels"
                ),
                line,
            )

    def test_repository_agent_manifest_maps_the_repository_icon(self):
        # The tracked Agent Plugins manifest and the tracked icon, copied into the
        # fixture: both interface icon keys name the icon and the gate accepts it.
        # Without the mapping in cleanlanguage/plugin.json this case fails.
        (self.root / AGENT).write_bytes(REAL_AGENT.read_bytes())
        (self.assets / "CL_icon.png").write_bytes(REAL_ICON.read_bytes())
        manifest = json.loads(REAL_AGENT.read_text(encoding="utf-8"))
        interface = manifest.get("extensions", {}).get("com.openai", {}).get("interface", {})
        for key in ("logo", "composerIcon"):
            self.assertEqual(
                interface.get(key), "./assets/CL_icon.png",
                f"cleanlanguage/plugin.json does not map {key} to the repository icon",
            )
        out = self.expect_pass()
        for field in (LOGO, COMPOSER):
            self.assertIn(
                f"{AGENT} field {field}: " + repr("./assets/CL_icon.png")
                + " is a PNG of 512 x 512 pixels, 41795 bytes.",
                out,
            )

    def test_dot_vcs_directory_is_pruned(self):
        hidden = self.root / ".git"
        hidden.mkdir()
        (hidden / "plugin.json").write_text("{}", encoding="utf-8")
        self.expect_pass()

    def test_nested_dot_vcs_directory_is_not_pruned(self):
        # Only the top-level .git directory is pruned: a manifest under a nested
        # .git directory, such as a vendored checkout, is still reconciled.
        nested = self.root / "vendor" / ".git"
        nested.mkdir(parents=True)
        (nested / "plugin.json").write_text("{}", encoding="utf-8")
        self.expect_exit(
            1, "manifest " + repr("vendor/.git/plugin.json") + " is on disk but not declared in MANIFESTS"
        )

    # Manifest set (M1, M2).

    def test_unlisted_manifest_on_disk_fails(self):
        (self.root / "extra").mkdir()
        (self.root / "extra" / "plugin.json").write_text("{}", encoding="utf-8")
        self.expect_exit(1, "manifest " + repr("extra/plugin.json") + " is on disk but not declared in MANIFESTS")

    def test_unlisted_marketplace_on_disk_fails(self):
        (self.root / "extra" / ".claude-plugin").mkdir(parents=True)
        (self.root / "extra" / ".claude-plugin" / "marketplace.json").write_text("{}", encoding="utf-8")
        self.expect_exit(
            1, "manifest " + repr("extra/.claude-plugin/marketplace.json") + " is on disk but not declared in MANIFESTS"
        )

    def test_undeclared_manifest_path_is_escaped_in_the_message(self):
        # A directory name read from disk is printed with repr, so a newline or an
        # ESC byte in it cannot start a new log line (such as ::error) or a
        # terminal escape sequence.
        name = "evil\n::error::spoof\x1b[31m"
        (self.root / name).mkdir()
        (self.root / name / "plugin.json").write_text("{}", encoding="utf-8")
        err = self.expect_exit(1, "is on disk but not declared in MANIFESTS")
        self.assertNotIn("\x1b", err)
        self.assertEqual(err.count("\n"), 1, err)
        self.assertTrue(err.endswith("\n"), err)
        self.assertIn("manifest " + repr(name + "/plugin.json") + " is on disk", err)

    def test_declared_manifest_set_and_root_are_exact(self):
        real_root, real_manifests, real_required, real_interface_required = self._saved
        self.assertEqual(real_root, MODULE_PATH.parent.parent)
        self.assertEqual(real_manifests, MANIFESTS)
        self.assertEqual(real_required, (CLAUDE,))
        self.assertEqual(real_interface_required, (AGENT,))
        self.assertEqual(gate.INTERFACE_PATH, ("extensions", "com.openai", "interface"))
        self.assertEqual(gate.REQUIRED_INTERFACE_ICON_KEYS, ("logo", "composerIcon"))
        self.assertEqual(gate.OPTIONAL_INTERFACE_ICON_KEYS, ("logoDark", "composerIconDark"))
        self.assertEqual(
            gate.INTERFACE_ICON_KEYS, ("logo", "composerIcon", "logoDark", "composerIconDark")
        )
        self.assertEqual(gate.INTERFACE_ICON_KEYS, tuple(key for key, _ in INTERFACE_KEYS))
        self.assertEqual(gate.COMPATIBILITY_DIRECTORY, ".codex-plugin")

    def test_codex_compatibility_manifest_is_refused(self):
        # A manifest in a .codex-plugin directory is refused by its own message,
        # before any manifest is loaded, wherever the directory lies, in any letter
        # case, and whether or not the manifest is declared: declaring one does not
        # get it read. Each file holds text that is not JSON, so a gate that loaded
        # a declared one would fail with another message.
        cases = (
            ("cleanlanguage/.codex-plugin", "plugin.json", False),
            ("cleanlanguage/.codex-plugin", "plugin.json", True),
            ("plugin/aiqt-guardrails-hooks/.codex-plugin", "plugin.json", False),
            (".codex-plugin", "marketplace.json", False),
            ("cleanlanguage/.codex-plugin", "nested/plugin.json", True),
            ("cleanlanguage/.Codex-Plugin", "plugin.json", False),
            ("cleanlanguage/.CODEX-PLUGIN", "plugin.json", True),
        )
        for folder, name, declare in cases:
            rel = folder + "/" + name
            with self.subTest(rel=rel, declare=declare):
                path = self.root / rel
                path.parent.mkdir(parents=True)
                path.write_text("not JSON", encoding="utf-8")
                gate.MANIFESTS = MANIFESTS + ((rel,) if declare else ())
                try:
                    err = self.expect_exit(1, "lies in a .codex-plugin directory")
                    self.assertEqual(
                        err, "check-manifest-icon: manifest " + repr(rel) + COMPATIBILITY_REFUSAL
                    )
                finally:
                    gate.MANIFESTS = MANIFESTS
                    shutil.rmtree(self.root / folder)
                # With the compatibility directory gone the fixture passes again, so
                # the refusal came from that manifest alone.
                self.expect_pass()

    def test_codex_compatibility_manifest_declared_but_absent_is_refused(self):
        # The refusal reads the declared set as well as the tree, so a declared
        # compatibility manifest is refused by name even when no file is on disk.
        rel = "cleanlanguage/.codex-plugin/plugin.json"
        gate.MANIFESTS = MANIFESTS + (rel,)
        err = self.expect_exit(1, "lies in a .codex-plugin directory")
        self.assertEqual(err, "check-manifest-icon: manifest " + repr(rel) + COMPATIBILITY_REFUSAL)

    def test_codex_compatibility_manifest_path_is_escaped_in_the_message(self):
        # The path is read from disk and printed with repr, so a newline or an ESC
        # byte in a directory above .codex-plugin cannot start a new log line or a
        # terminal escape sequence.
        name = "evil\n::error::spoof\x1b[31m"
        (self.root / name / ".codex-plugin").mkdir(parents=True)
        (self.root / name / ".codex-plugin" / "plugin.json").write_text("{}", encoding="utf-8")
        err = self.expect_exit(1, "lies in a .codex-plugin directory")
        self.assertNotIn("\x1b", err)
        self.assertEqual(err.count("\n"), 1, err)
        self.assertEqual(
            err,
            "check-manifest-icon: manifest " + repr(name + "/.codex-plugin/plugin.json")
            + COMPATIBILITY_REFUSAL,
        )

    def test_codex_directory_without_a_manifest_name_is_not_seen(self):
        # The residual the gate states: the tree walk looks only for symlinks to a
        # directory and for files whose name in lower case is plugin.json or
        # marketplace.json, so a real .codex-plugin directory that holds no such
        # file passes unseen, and so do a file that is only named .codex-plugin and
        # a symlink of that name to an absent target.
        (self.root / "cleanlanguage" / ".codex-plugin").mkdir()
        (self.root / "cleanlanguage" / ".codex-plugin" / "settings.json").write_text("{}", encoding="utf-8")
        (self.root / "plugin" / ".codex-plugin").write_text("a file", encoding="utf-8")
        os.symlink("absent", self.root / ".codex-plugin")
        self.expect_pass()

    def test_symlink_to_a_directory_is_refused(self):
        # The tree walk does not follow a symlink to a directory, so the gate
        # refuses, by its own message, one that the walk lists as a directory. The
        # 7 links below, 1 at a time, lie at 3 depths and leave the tree, stay in
        # it, or circle. The directory outside holds a manifest that is not JSON,
        # so a gate that followed a link to it would fail with another message.
        with tempfile.TemporaryDirectory() as outside:
            Path(outside, "plugin.json").write_text("not JSON", encoding="utf-8")
            cases = (
                ("cleanlanguage/.codex-plugin", outside),
                ("cleanlanguage/.Codex-Plugin", outside),
                ("cleanlanguage/.codex-plugin", ".claude-plugin"),
                ("alias", outside),
                ("deep/er/other", "../../cleanlanguage"),
                ("cleanlanguage/circle", "."),
                ("plugin/circle", ".."),
            )
            for rel, target in cases:
                with self.subTest(rel=rel, target=target):
                    link = self.root / rel
                    link.parent.mkdir(parents=True, exist_ok=True)
                    os.symlink(target, link)
                    try:
                        err = self.expect_exit(1, "is a symlink")
                        self.assertEqual(err, "check-manifest-icon: directory " + repr(rel) + LINK_REFUSAL)
                    finally:
                        link.unlink()
                    # With the link gone the fixture passes again, so the refusal
                    # came from that link alone.
                    self.expect_pass()

    def test_symlinks_to_directories_are_refused_in_sorted_order(self):
        # Of 2 links the gate names the one that sorts first, whatever order the
        # directory listing gives them in. The order of a set of str changes with
        # the hash seed, so the 2 names are chosen in this process: a set gives
        # back the one that sorts last first, whichever of the 2 it is given first.
        def held(*names):
            links = set()
            for name in names:
                links.add(name)
            return list(links)

        names = [letter * 2 for letter in "abcdefghijklmnopqrstuvwxyz"]
        first, last = next(
            (first, last)
            for first in names
            for last in names
            if first < last and held(first, last) == held(last, first) == [last, first]
        )
        os.symlink("plugin", self.root / last)
        os.symlink("plugin", self.root / first)
        err = self.expect_exit(1, "is a symlink")
        self.assertEqual(err, "check-manifest-icon: directory " + repr(first) + LINK_REFUSAL)

    def test_symlink_to_a_directory_is_escaped_in_the_message(self):
        # The name of a link is read from disk and printed with repr, so a line
        # feed or an ESC byte in it cannot start a new log line (such as ::error)
        # or a terminal escape sequence.
        name = "evil\n::error::spoof\x1b[31m"
        os.symlink("plugin", self.root / name)
        err = self.expect_exit(1, "is a symlink")
        self.assertNotIn("\x1b", err)
        self.assertEqual(err.count("\n"), 1, err)
        self.assertEqual(err, "check-manifest-icon: directory " + repr(name) + LINK_REFUSAL)

    def test_symlink_named_as_the_pruned_directory_below_the_top_is_refused(self):
        # Only the top-level .git entry is pruned: below the top the name .git
        # exempts no link, so this symlink to a directory is refused.
        with tempfile.TemporaryDirectory() as outside:
            Path(outside, "plugin.json").write_text("not JSON", encoding="utf-8")
            (self.root / "vendor").mkdir()
            os.symlink(outside, self.root / "vendor" / ".git")
            err = self.expect_exit(1, "is a symlink")
            self.assertEqual(
                err, "check-manifest-icon: directory " + repr("vendor/.git") + LINK_REFUSAL
            )

    def test_manifest_name_in_another_letter_case_is_refused_as_undeclared(self):
        # A manifest name is compared in lower case, so Plugin.json counts as found.
        # Only the exact name is declared, so it is refused as on disk and not
        # declared. It lies in a folder of its own that holds no other manifest: a
        # file system without letter case would write it into a plugin.json beside it.
        rel = "other/Plugin.json"
        (self.root / rel).parent.mkdir()
        (self.root / rel).write_text("{}", encoding="utf-8")
        err = self.expect_exit(1, "is on disk but not declared in MANIFESTS")
        self.assertEqual(
            err,
            "check-manifest-icon: manifest " + repr(rel) + " is on disk but not "
            "declared in MANIFESTS; add it and review its icon fields\n",
        )
        # With the file gone the fixture passes again, so the refusal came from
        # that file alone.
        (self.root / rel).unlink()
        self.expect_pass()

    def test_manifest_name_in_another_letter_case_in_a_codex_directory_is_refused(self):
        # In a .codex-plugin directory such a name is refused by the rule of that
        # directory, which is applied first.
        rel = "cleanlanguage/.codex-plugin/MARKETPLACE.JSON"
        (self.root / rel).parent.mkdir()
        (self.root / rel).write_text("{}", encoding="utf-8")
        err = self.expect_exit(1, "lies in a .codex-plugin directory")
        self.assertEqual(err, "check-manifest-icon: manifest " + repr(rel) + COMPATIBILITY_REFUSAL)
        shutil.rmtree((self.root / rel).parent)
        self.expect_pass()

    def test_symlink_named_as_the_pruned_directory_is_pruned(self):
        # The top-level .git entry is pruned before the walk looks for links, so a
        # .git that is a symlink to a directory is neither refused nor followed.
        with tempfile.TemporaryDirectory() as outside:
            Path(outside, "plugin.json").write_text("not JSON", encoding="utf-8")
            os.symlink(outside, self.root / ".git")
            self.expect_pass()

    def test_near_codex_directory_name_is_an_ordinary_directory(self):
        # Only a directory named .codex-plugin is refused. A manifest in a directory
        # whose name merely starts with that name is reconciled and loaded as any
        # other manifest is.
        rel = "cleanlanguage/.codex-plugin.bak/plugin.json"
        (self.root / rel).parent.mkdir()
        (self.root / rel).write_text("not JSON", encoding="utf-8")
        self.expect_exit(1, "manifest " + repr(rel) + " is on disk but not declared in MANIFESTS")
        gate.MANIFESTS = MANIFESTS + (rel,)
        self.expect_exit(1, f"{rel} is not valid JSON")

    def test_refused_manifests_are_named_in_sorted_order(self):
        # Of 2 manifests that the same rule refuses, each refusal names the one that
        # sorts first: first the 2 in a .codex-plugin directory, then the 2 that are
        # on disk and not declared.
        for folder in ("zz", "aa"):
            (self.root / folder / ".codex-plugin").mkdir(parents=True)
            (self.root / folder / ".codex-plugin" / "plugin.json").write_text("{}", encoding="utf-8")
        err = self.expect_exit(1, "lies in a .codex-plugin directory")
        self.assertEqual(
            err, "check-manifest-icon: manifest " + repr("aa/.codex-plugin/plugin.json") + COMPATIBILITY_REFUSAL
        )
        for folder in ("zz", "aa"):
            shutil.rmtree(self.root / folder / ".codex-plugin")
            (self.root / folder / "plugin.json").write_text("{}", encoding="utf-8")
        err = self.expect_exit(1, "is on disk but not declared in MANIFESTS")
        self.assertEqual(
            err,
            "check-manifest-icon: manifest " + repr("aa/plugin.json") + " is on disk but not "
            "declared in MANIFESTS; add it and review its icon fields\n",
        )

    def test_tree_walk_oserror_fails_closed(self):
        with mock.patch.object(gate.os, "walk", side_effect=OSError("walk refused")):
            self.expect_exit(3, "could not be listed")

    def test_tree_walk_unlistable_directory_fails_closed(self):
        real_scandir = os.scandir
        target = self.root / "plugin"

        def fake_scandir(path="."):
            if Path(os.fsdecode(path)) == target:
                raise PermissionError(13, "Permission denied", str(path))
            return real_scandir(path)

        with mock.patch.object(gate.os, "scandir", side_effect=fake_scandir):
            self.expect_exit(3, "could not be listed")

    def test_listed_manifest_absent_fails_closed(self):
        (self.root / HOOKS).unlink()
        self.expect_exit(3, f"{HOOKS} could not be read")

    def test_manifest_unreadable_fails_closed(self):
        (self.root / CLAUDE).write_bytes(b"\xff")
        self.expect_exit(3, "could not be read")

    def test_manifest_invalid_json_fails(self):
        (self.root / CLAUDE).write_text("{", encoding="utf-8")
        self.expect_exit(1, "is not valid JSON")

    def test_manifest_non_standard_constants_fail(self):
        for constant in ("NaN", "Infinity", "-Infinity"):
            with self.subTest(constant=constant):
                (self.root / CLAUDE).write_text("{\"x\": " + constant + "}", encoding="utf-8")
                self.expect_exit(1, "non-standard JSON constant " + repr(constant))

    def test_manifest_not_object_fails(self):
        (self.root / CLAUDE).write_text("[1]", encoding="utf-8")
        self.expect_exit(1, "is not a JSON object")

    def test_manifest_json_recursion_fails_closed(self):
        with mock.patch.object(gate.json, "loads", side_effect=RecursionError):
            self.expect_exit(3, "could not be decoded")

    def test_manifest_duplicate_icon_key_fails(self):
        # json.loads keeps the last value, so without the refusal the first icon,
        # which names a missing file, would never be examined and the gate would
        # pass on the second. The escaped form decodes to the same key.
        for key in ("\"icon\"", "\"\\u0069con\""):
            with self.subTest(key=key):
                (self.root / CLAUDE).write_text(
                    "{\"name\": \"cleanlanguage\", \"icon\": \"./assets/missing.png\", "
                    + key
                    + ": \"./assets/CL_icon.png\"}",
                    encoding="utf-8",
                )
                err = self.expect_exit(1, CLAUDE + " has a duplicate key " + repr("icon"))
                self.assertEqual(
                    err,
                    "check-manifest-icon: " + CLAUDE + " has a duplicate key "
                    + repr("icon") + " in a JSON object; only one value per key can be "
                    "examined\n",
                )

    def test_marketplace_plugin_entry_duplicate_key_fails(self):
        # The refusal reaches every object, not only the top level.
        (self.root / MARKET).write_text(
            "{\"name\": \"m\", \"plugins\": [{\"name\": \"a\", \"name\": \"cleanlanguage\"}]}",
            encoding="utf-8",
        )
        self.expect_exit(1, MARKET + " has a duplicate key " + repr("name"))

    def test_same_key_in_separate_objects_passes(self):
        # A key repeated across distinct objects is not a duplicate.
        self.write_json(MARKET, {"name": "m", "plugins": [{"name": "a"}, {"name": "b"}]})
        self.expect_pass()

    # Manifest paths (M2): no symlink anywhere, regular file, opened without following.

    def test_manifest_symlink_file_fails(self):
        real = self.root / "cleanlanguage" / ".claude-plugin" / "real.json"
        real.write_text(json.dumps(self.claude), encoding="utf-8")
        (self.root / CLAUDE).unlink()
        os.symlink("real.json", self.root / CLAUDE)
        self.expect_exit(1, f"{CLAUDE} path component " + repr("plugin.json") + " is a symlink")

    def test_manifest_symlink_directory_fails(self):
        with tempfile.TemporaryDirectory() as outside:
            Path(outside, "plugin.json").write_text(json.dumps(self.claude), encoding="utf-8")
            shutil.rmtree(self.root / "cleanlanguage" / ".claude-plugin")
            os.symlink(outside, self.root / "cleanlanguage" / ".claude-plugin")
            self.expect_exit(1, f"{CLAUDE} path component " + repr(".claude-plugin") + " is a symlink")

    def test_manifest_component_not_directory_fails(self):
        shutil.rmtree(self.root / "plugin")
        (self.root / "plugin").write_text("not a directory", encoding="utf-8")
        self.expect_exit(
            1, "plugin/.claude-plugin/marketplace.json path component " + repr("plugin") + " is not a directory"
        )

    def test_manifest_is_directory_fails(self):
        (self.root / HOOKS).unlink()
        (self.root / HOOKS).mkdir()
        self.expect_exit(1, f"{HOOKS} is not a regular file")

    def test_non_regular_manifest_is_never_opened(self):
        (self.root / HOOKS).unlink()
        os.mkfifo(self.root / HOOKS)
        real_open = os.open
        calls = []

        def spy(path, *args, **kwargs):
            calls.append(Path(os.fsdecode(path)))
            return real_open(path, *args, **kwargs)

        with mock.patch.object(gate.os, "open", side_effect=spy):
            self.expect_exit(1, f"{HOOKS} is not a regular file")
        self.assertNotIn(self.root / HOOKS, calls)
        self.assertEqual(len(calls), 4)

    def test_manifest_lstat_oserror_fails_closed(self):
        real_lstat = os.lstat
        target = self.root / "cleanlanguage" / ".claude-plugin"

        def fake_lstat(path, *args, **kwargs):
            if Path(os.fsdecode(path)) == target:
                raise PermissionError(13, "Permission denied", str(path))
            return real_lstat(path, *args, **kwargs)

        with mock.patch.object(gate.os, "lstat", side_effect=fake_lstat):
            self.expect_exit(3, f"{CLAUDE} could not be read")

    def test_manifest_open_oserror_fails_closed(self):
        with self.scoped_io(manifests=True, open_error=PermissionError(13, "Permission denied")) as attempts:
            self.expect_exit(3, f"{MARKET} could not be read")
        self.assertEqual(len(attempts), 1)

    def test_manifest_fstat_non_regular_fails(self):
        fifo_mode = os.stat_result((0o010644, 0, 0, 1, 0, 0, 100, 0, 0, 0))
        with self.scoped_io(manifests=True, fstat_result=fifo_mode):
            self.expect_exit(1, f"{MARKET} is not a regular file")

    def test_manifest_read_stops_at_end_of_file(self):
        with self.scoped_io(manifests=True, read_result=b""):
            self.expect_exit(1, f"{MARKET} is not valid JSON")

    def test_manifest_read_oserror_fails_closed(self):
        with self.scoped_io(manifests=True, read_error=OSError(5, "Input/output error")):
            self.expect_exit(3, f"{MARKET} could not be read: [Errno 5]")

    def test_manifest_final_symlink_missed_by_lstat_is_refused_by_open(self):
        real = self.root / "cleanlanguage" / ".claude-plugin" / "real.json"
        real.write_text(json.dumps(self.claude), encoding="utf-8")
        (self.root / CLAUDE).unlink()
        os.symlink("real.json", self.root / CLAUDE)
        real_lstat = os.lstat
        target = self.root / CLAUDE

        def fake_lstat(path, *args, **kwargs):
            if Path(os.fsdecode(path)) == target:
                return os.stat(path)
            return real_lstat(path, *args, **kwargs)

        with mock.patch.object(gate.os, "lstat", side_effect=fake_lstat):
            self.expect_exit(3, f"{CLAUDE} could not be read: [Errno {errno.ELOOP}]")

    def test_open_flags_refuse_symlinks_and_never_block(self):
        real_open = os.open
        seen = []

        def spy(path, flags, *args, **kwargs):
            seen.append((Path(os.fsdecode(path)).suffix, flags))
            return real_open(path, flags, *args, **kwargs)

        with mock.patch.object(gate.os, "open", side_effect=spy):
            self.expect_pass()
        # The icon is opened once for each of the 3 fields that name it.
        self.assertEqual(sorted(suffix for suffix, _ in seen), [".json"] * 5 + [".png"] * 3)
        for suffix, flags in seen:
            with self.subTest(suffix=suffix):
                for label, bit in (("O_NOFOLLOW", os.O_NOFOLLOW), ("O_NONBLOCK", os.O_NONBLOCK),
                                   ("O_CLOEXEC", os.O_CLOEXEC)):
                    self.assertEqual(flags | bit, flags, f"{suffix} open lacks {label}")
                self.assertNotEqual(flags | os.O_WRONLY, flags)
                self.assertNotEqual(flags | os.O_RDWR, flags)

    # Required icon and marketplace scope (M3, M4).

    def test_icon_missing_from_required_manifest_fails(self):
        del self.claude["icon"]
        self.write_json(CLAUDE, self.claude)
        self.expect_exit(1, f"{CLAUDE} field icon is missing")

    def test_required_manifest_not_declared_fails(self):
        gate.REQUIRED_ICON_MANIFESTS = (CLAUDE, "other/.claude-plugin/plugin.json")
        self.expect_exit(1, "required icon manifest other/.claude-plugin/plugin.json is not declared")

    def test_no_icon_checked_is_vacuous(self):
        gate.REQUIRED_ICON_MANIFESTS = ()
        gate.REQUIRED_INTERFACE_ICON_MANIFESTS = ()
        del self.claude["icon"]
        self.write_json(CLAUDE, self.claude)
        self.write_json(AGENT, {"name": "cleanlanguage"})
        self.expect_exit(1, "no icon field was checked")

    def test_interface_mapping_missing_from_required_manifest_fails(self):
        # The Agent Plugins manifest without the mapping, at each level it can lack.
        # logoDark and composerIconDark stand in for neither required key. The
        # message states the one reason the vendor pages give, that Codex package
        # validation requires both keys, and that whether ChatGPT shows these keys
        # is not stated there; it claims no more than that.
        icon = "./assets/CL_icon.png"
        cases = (
            ({"name": "cleanlanguage"}, LOGO),
            ({"name": "cleanlanguage", "extensions": {}}, LOGO),
            ({"name": "cleanlanguage", "extensions": {"com.openai": {}}}, LOGO),
            ({"name": "cleanlanguage", "extensions": {"org.example": {"interface": {"logo": icon}}}}, LOGO),
            (agent_manifest({}), LOGO),
            (agent_manifest({"composerIcon": icon}), LOGO),
            (agent_manifest({"logo": icon}), COMPOSER),
            (agent_manifest({"logo": icon, "composericon": icon}), COMPOSER),
            (agent_manifest({"logoDark": icon, "composerIconDark": icon}), LOGO),
            (agent_manifest({"logoDark": icon, "composerIcon": icon, "composerIconDark": icon}), LOGO),
            (agent_manifest({"logo": icon, "logoDark": icon, "composerIconDark": icon}), COMPOSER),
        )
        for manifest, field in cases:
            with self.subTest(manifest=manifest):
                self.write_json(AGENT, manifest)
                err = self.expect_exit(1, f"{AGENT} field {field} is missing")
                self.assertEqual(
                    err,
                    f"check-manifest-icon: {AGENT} field {field} is missing; Codex package "
                    "validation requires both logo and composerIcon in the Agent Plugins "
                    "manifest (whether ChatGPT shows these keys is not stated in the vendor "
                    "pages)\n",
                )

    def test_required_interface_manifest_not_declared_fails(self):
        gate.REQUIRED_INTERFACE_ICON_MANIFESTS = (AGENT, "other/plugin.json")
        self.expect_exit(1, "required icon manifest other/plugin.json is not declared")

    def test_interface_level_not_object_fails(self):
        cases = (
            ({"extensions": []}, "extensions"),
            ({"extensions": "./assets/CL_icon.png"}, "extensions"),
            ({"extensions": None}, "extensions"),
            ({"extensions": {"com.openai": None}}, "extensions.com.openai"),
            ({"extensions": {"com.openai": {"interface": None}}}, "extensions.com.openai.interface"),
            ({"extensions": {"com.openai": {"interface": ["./assets/CL_icon.png"]}}},
             "extensions.com.openai.interface"),
        )
        for rel in (AGENT, HOOKS):
            for manifest, field in cases:
                with self.subTest(rel=rel, manifest=manifest):
                    self.write_json(rel, {"name": "x", **manifest})
                    self.expect_exit(1, f"{rel} field {field} must be a JSON object")
            self.write_json(AGENT, agent_manifest(
                {"logo": "./assets/CL_icon.png", "composerIcon": "./assets/CL_icon.png"}
            ))

    def test_interface_icon_values_are_checked(self):
        # Each of the 4 interface icon keys goes through the same path, file and
        # image checks as a top-level icon, and the message names the key. For
        # logoDark and composerIconDark the manifest holds both required keys with a
        # good value, so only the check of that key can refuse it.
        (self.assets / "small.png").write_bytes(make_png(48, 48))
        (self.assets / "wide.png").write_bytes(make_png(600, 512))
        (self.assets / "vector.svg").write_text("<svg xmlns='http://www.w3.org/2000/svg'/>", encoding="utf-8")
        good = "./assets/CL_icon.png"
        cases = (
            (123, "must be a non-empty string"),
            (None, "must be a non-empty string"),
            ("", "must be a non-empty string"),
            (0, "must be a non-empty string"),
            (False, "must be a non-empty string"),
            ("assets/CL_icon.png", "must be a canonical ./relative path"),
            ("./assets/../assets/CL_icon.png", "must be a canonical ./relative path"),
            ("./assets/absent.png", "icon file does not exist"),
            ("./assets/small.png", "48 x 48 pixels; each side must be 512 to 2048"),
            ("./assets/wide.png", "600 x 512 pixels; it must be square"),
            ("./assets/vector.svg", "is neither PNG nor JPEG by file signature"),
        )
        for key, field in INTERFACE_KEYS:
            for value, needle in cases:
                with self.subTest(key=key, value=value):
                    self.write_json(AGENT, agent_manifest({"logo": good, "composerIcon": good, key: value}))
                    err = self.expect_exit(1, needle)
                    # The field name ends at a space or a colon, so the message for
                    # logo cannot be taken for one that names logoDark.
                    named = f"check-manifest-icon: {AGENT} field {field}"
                    self.assertTrue(err.startswith((named + " ", named + ": ")), err)

    def test_dark_interface_icon_keys_are_checked_when_present_and_never_required(self):
        # Without logoDark and composerIconDark the fixture passes on 3 fields. With
        # either or both, each present key is checked and prints its own line, after
        # the 2 required keys and in the order logoDark, composerIconDark.
        (self.assets / "dark.png").write_bytes(make_png(1024, 1024))
        (self.assets / "dark.jpg").write_bytes(make_jpeg(600, 600))
        good = "./assets/CL_icon.png"
        required = {"logo": good, "composerIcon": good}
        head = [
            f"check-manifest-icon: {CLAUDE} field icon: " + repr(good) + " is a PNG of 512 x 512 pixels",
            f"check-manifest-icon: {AGENT} field {LOGO}: " + repr(good) + " is a PNG of 512 x 512 pixels",
            f"check-manifest-icon: {AGENT} field {COMPOSER}: " + repr(good) + " is a PNG of 512 x 512 pixels",
        ]
        logo_dark = (f"check-manifest-icon: {AGENT} field {LOGO_DARK}: " + repr("./assets/dark.png")
                     + " is a PNG of 1024 x 1024 pixels")
        composer_dark = (f"check-manifest-icon: {AGENT} field {COMPOSER_DARK}: " + repr("./assets/dark.jpg")
                         + " is a JPEG of 600 x 600 pixels")
        cases = (
            ({}, []),
            ({"logoDark": "./assets/dark.png"}, [logo_dark]),
            ({"composerIconDark": "./assets/dark.jpg"}, [composer_dark]),
            ({"composerIconDark": "./assets/dark.jpg", "logoDark": "./assets/dark.png"},
             [logo_dark, composer_dark]),
        )
        for extra, tail in cases:
            with self.subTest(extra=extra):
                self.write_json(AGENT, agent_manifest({**required, **extra}))
                lines = self.expect_pass().strip().splitlines()
                self.assertEqual(len(lines), 3 + len(tail), lines)
                for line, start in zip(lines, head + tail):
                    self.assertTrue(line.startswith(start), line)

    def test_interface_icon_resolves_against_the_manifest_directory(self):
        # The Agent Plugins manifest lies in the plugin root itself, so its paths
        # resolve against cleanlanguage/, and each key can name its own file.
        (self.assets / "logo.jpg").write_bytes(make_jpeg(1024, 1024))
        self.write_json(AGENT, agent_manifest(
            {"logo": "./assets/logo.jpg", "composerIcon": "./assets/CL_icon.png"}
        ))
        out = self.expect_pass()
        self.assertIn(f"{AGENT} field {LOGO}: " + repr("./assets/logo.jpg") + " is a JPEG of 1024 x 1024", out)
        self.assertIn(f"{AGENT} field {COMPOSER}: " + repr("./assets/CL_icon.png") + " is a PNG of 512 x 512", out)

    def test_interface_icon_in_another_plugin_manifest_is_checked(self):
        # Each of the 4 keys is checked wherever it is present, not only in the
        # manifest that must carry the 2 required ones.
        for key, field in INTERFACE_KEYS:
            with self.subTest(key=key):
                self.write_json(HOOKS, {"name": "hooks", **agent_manifest({key: "./missing.png"})})
                self.expect_exit(1, f"{HOOKS} field {field}: icon file does not exist")

    def test_interface_icon_in_another_plugin_resolves_against_its_own_root(self):
        # An interface icon path resolves against the root of the plugin whose
        # manifest holds it: the hooks plugin finds its own hooks.png, and does not
        # find the icon that lies under cleanlanguage/.
        hooks_root = self.root / "plugin" / "aiqt-guardrails-hooks"
        (hooks_root / "hooks.png").write_bytes(make_png(600, 600))
        self.write_json(HOOKS, {"name": "hooks", "extensions": {"com.openai": {"interface": {"logo": "./hooks.png"}}}})
        out = self.expect_pass()
        self.assertIn(f"{HOOKS} field {LOGO}: " + repr("./hooks.png") + " is a PNG of 600 x 600", out)
        self.write_json(
            HOOKS, {"name": "hooks", "extensions": {"com.openai": {"interface": {"logo": "./assets/CL_icon.png"}}}}
        )
        self.expect_exit(1, f"{HOOKS} field {LOGO}: icon file does not exist")

    def test_marketplace_interface_icon_fails(self):
        for key, field in INTERFACE_KEYS:
            with self.subTest(key=key):
                self.write_json(MARKET, {"plugins": [], **agent_manifest({key: "./x.png"})})
                self.expect_exit(
                    1, f"{MARKET} field {field}: an icon in a marketplace manifest is not supported"
                )

    def test_marketplace_icon_fails(self):
        self.write_json(MARKET, {"name": "m", "icon": "./x.png", "plugins": []})
        self.expect_exit(1, f"{MARKET} field icon: an icon in a marketplace manifest is not supported")
        self.write_json(MARKET, {"name": "m", "plugins": [{"name": "a"}, "icon", {"icon": "./x.png"}]})
        self.expect_exit(1, f"{MARKET} field plugins[2].icon: an icon in a marketplace manifest")

    def test_marketplace_icon_under_a_name_in_another_letter_case_fails(self):
        # The marketplace rule folds letter case as the walk does. The icon is a
        # file that passes every other check, so a gate that compared the exact
        # name would pass here.
        rel = "vendor/Marketplace.json"
        (self.root / "vendor").mkdir()
        (self.root / "vendor" / "x.png").write_bytes(make_png(512, 512))
        self.write_json(rel, {"name": "v", "icon": "./x.png", "plugins": []})
        gate.MANIFESTS = MANIFESTS + (rel,)
        self.expect_exit(1, f"{rel} field icon: an icon in a marketplace manifest is not supported")

    def test_plugin_entry_icon_in_plugin_manifest_is_checked(self):
        self.write_json(HOOKS, {"name": "hooks", "plugins": [{"icon": "./missing.png"}]})
        self.expect_exit(1, f"{HOOKS} field plugins[0].icon: icon file does not exist")

    def test_other_manifest_icon_resolves_against_its_plugin_root(self):
        hooks_root = self.root / "plugin" / "aiqt-guardrails-hooks"
        (hooks_root / "hooks.png").write_bytes(make_png(600, 600))
        self.write_json(HOOKS, {"name": "hooks", "icon": "./hooks.png"})
        out = self.expect_pass()
        self.assertIn(f"{HOOKS} field icon: " + repr("./hooks.png") + " is a PNG of 600 x 600", out)

    # Path syntax (P1-P3).

    def test_icon_not_string_fails(self):
        for value in (123, None, ["./a.png"]):
            with self.subTest(value=value):
                self.set_icon_value(value)
                self.expect_exit(1, "must be a non-empty string")

    def test_icon_empty_or_whitespace_fails(self):
        for value in ("", "   "):
            with self.subTest(value=value):
                self.set_icon_value(value)
                self.expect_exit(1, "must be a non-empty string")

    def test_icon_absolute_path_fails(self):
        self.set_icon_value("/etc/passwd")
        self.expect_exit(1, "must be a canonical ./relative path")

    def test_icon_traversal_fails(self):
        for value in ("../x.png", "./a/../../x.png", "./assets/./CL_icon.png",
                      "./assets//CL_icon.png", "./assets/CL_icon.png/", "./", "./..", ".//x"):
            with self.subTest(value=value):
                self.set_icon_value(value)
                self.expect_exit(1, "must be a canonical ./relative path")

    def test_icon_without_dot_slash_fails(self):
        self.set_icon_value("assets/CL_icon.png")
        self.expect_exit(1, "must be a canonical ./relative path")

    def test_icon_backslash_fails(self):
        self.set_icon_value(".\\assets\\CL_icon.png")
        self.expect_exit(1, "backslash")

    def test_icon_nul_fails(self):
        self.set_icon_value("./assets/CL_icon.png\x00")
        self.expect_exit(1, "must hold only printable ASCII characters")

    def test_icon_control_and_surrogate_fail(self):
        for value in ("./assets/CL\x01icon.png", "./assets/CL\x7ficon.png",
                      "./assets/CL\nicon.png", "./assets/CL\x1ficon.png", "./assets/CL\ud800icon.png",
                      "./assets/CL\udffficon.png"):
            with self.subTest(value=value):
                self.set_icon_value(value)
                self.expect_exit(
                    1,
                    "must hold only printable ASCII characters, 0x21 to 0x7E, other "
                    "than the backslash",
                )

    def test_icon_format_and_separator_characters_fail(self):
        # U+009B (CSI) and U+0085 (NEL) are C1 controls, U+202E is the
        # right-to-left override, U+2028 and U+2029 are the line and paragraph
        # separators; each can alter how a log line or terminal renders, so each
        # is refused even when the file it names exists. U+0378 is unassigned.
        for name in ("CL\x9bicon.png", "CL\x85icon.png",
                     "CL\N{RIGHT-TO-LEFT OVERRIDE}icon.png",
                     "CL\N{LINE SEPARATOR}icon.png",
                     "CL\N{PARAGRAPH SEPARATOR}icon.png",
                     "CL\u0378icon.png"):
            with self.subTest(name=ascii(name)):
                self.set_icon(name, make_png(512, 512))
                self.expect_exit(1, "must hold only printable ASCII characters")

    def test_icon_characters_outside_the_allowlist_fail(self):
        # P2 is an allowlist, every character printable ASCII 0x21 to 0x7E other
        # than the backslash: a space (0x20), a non-breaking space (U+00A0), a
        # combining mark (U+0336), and a private-use character (U+E000) are all
        # refused even when the file each names exists. The last three passed a
        # category denylist (Zs, Mn, Co). Each character is built with chr() so
        # this file stays ASCII.
        for code in (0x20, 0xA0, 0x336, 0xE000):
            name = "CL" + chr(code) + "icon.png"
            with self.subTest(name=ascii(name)):
                self.set_icon(name, make_png(512, 512))
                self.expect_exit(1, "must hold only printable ASCII characters")

    def test_icon_allowlist_endpoints_pass(self):
        # P2 endpoints: 0x21 (!) and 0x7E (~) are the first and last characters the
        # allowlist accepts; 0x20 and 0x7F are refused by the tests above.
        self.set_icon("a!b~c.png", make_png(512, 512))
        out = self.expect_pass()
        self.assertIn(repr("./assets/a!b~c.png") + " is a PNG of 512 x 512 pixels", out)

    def test_icon_refused_character_outside_the_file_name_fails(self):
        # The refusal reads the whole value, not only the file name: a refused
        # character in a directory component or in the "./" prefix region is
        # refused the same way.
        for value in ("./as" + chr(0x336) + "sets/CL_icon.png",
                      "." + chr(0xA0) + "/assets/CL_icon.png",
                      chr(0x2044) + "/assets/CL_icon.png",
                      ". /assets/CL_icon.png"):
            with self.subTest(value=ascii(value)):
                self.set_icon_value(value)
                self.expect_exit(1, "must hold only printable ASCII characters")

    # Filesystem (F1-F5).

    def test_icon_file_missing_fails(self):
        self.set_icon_value("./assets/absent.png")
        self.expect_exit(1, "icon file does not exist")

    def test_icon_parent_missing_fails(self):
        self.set_icon_value("./nowhere/CL_icon.png")
        self.expect_exit(1, "icon file does not exist")

    def test_icon_symlink_final_component_fails(self):
        (self.assets / "real.png").write_bytes(make_png(512, 512))
        os.symlink("real.png", self.assets / "link.png")
        self.set_icon_value("./assets/link.png")
        self.expect_exit(1, "path component " + repr("link.png") + " of")

    def test_icon_symlink_directory_component_outside_fails(self):
        with tempfile.TemporaryDirectory() as outside:
            Path(outside, "CL_icon.png").write_bytes(make_png(512, 512))
            shutil.rmtree(self.assets)
            os.symlink(outside, self.assets)
            self.expect_exit(1, "is a symlink")

    def test_plugin_root_symlink_outside_repository_fails(self):
        with tempfile.TemporaryDirectory() as outside:
            moved = Path(outside) / "cleanlanguage"
            shutil.move(str(self.root / "cleanlanguage"), str(moved))
            os.symlink(moved, self.root / "cleanlanguage")
            self.expect_exit(1, "component " + repr("cleanlanguage") + " is a symlink")

    def test_symlinked_plugin_root_inside_repository_fails(self):
        hidden = self.root / ".git"
        hidden.mkdir()
        shutil.move(str(self.root / "cleanlanguage"), str(hidden / "qa-root"))
        os.symlink(".git/qa-root", self.root / "cleanlanguage")
        self.expect_exit(1, "component " + repr("cleanlanguage") + " is a symlink")

    def test_check_icon_refuses_symlinked_plugin_root(self):
        shutil.move(str(self.root / "cleanlanguage"), str(self.root / "real-plugin"))
        os.symlink("real-plugin", self.root / "cleanlanguage")
        code, text = self.run_check_icon(self.root / "cleanlanguage")
        self.assertEqual(code, 1, text)
        self.assertIn("plugin root component " + repr("cleanlanguage") + " is a symlink", text)

    def test_check_icon_refuses_plugin_root_that_is_not_a_directory(self):
        code, text = self.run_check_icon(self.root / "cleanlanguage" / "plugin.json")
        self.assertEqual(code, 1, text)
        self.assertIn("plugin root component " + repr("plugin.json") + " is not a directory", text)

    def test_check_icon_plugin_root_outside_repository_root_fails_closed(self):
        with tempfile.TemporaryDirectory() as outside:
            code, text = self.run_check_icon(Path(outside))
        self.assertEqual(code, 3, text)
        self.assertIn("is not inside the repository root", text)

    def test_check_icon_plugin_root_path_is_escaped_in_the_message(self):
        # The plugin root and repository root paths are printed with repr, so a
        # newline or an ESC byte in either cannot spoof a log line.
        with tempfile.TemporaryDirectory(prefix="evil\n::error::\x1b[31m") as outside:
            code, text = self.run_check_icon(Path(outside))
        self.assertEqual(code, 3, text)
        self.assertNotIn("\x1b", text)
        self.assertEqual(text.count("\n"), 1, text)
        self.assertIn(
            "plugin root " + repr(outside) + " is not inside the repository root " + repr(str(self.root)), text
        )

    def test_check_icon_plugin_root_uninspectable_fails_closed(self):
        real_lstat = os.lstat
        target = self.root / "cleanlanguage"

        def fake_lstat(path, *args, **kwargs):
            if Path(os.fsdecode(path)) == target:
                raise PermissionError(13, "Permission denied", str(path))
            return real_lstat(path, *args, **kwargs)

        with mock.patch.object(gate.os, "lstat", side_effect=fake_lstat):
            code, text = self.run_check_icon(target)
        self.assertEqual(code, 3, text)
        self.assertIn("plugin root component " + repr("cleanlanguage") + " could not be inspected", text)

    def test_check_icon_resolving_outside_repository_fails(self):
        with tempfile.TemporaryDirectory() as outside:
            code, text = self.run_check_icon(self.root / "cleanlanguage", Path(outside).resolve())
        self.assertEqual(code, 1, text)
        self.assertIn("resolves outside the repository", text)

    def test_icon_resolving_outside_plugin_root_fails(self):
        other = self.root / "other"
        other.mkdir()
        (other / "CL_icon.png").write_bytes(make_png(512, 512))
        shutil.rmtree(self.assets)
        os.symlink("../other", self.assets)
        real_lstat = os.lstat
        lied = []

        def fake_lstat(path, *args, **kwargs):
            # Lie only to the gate walk, as a directory swapped in after it would; the
            # tree walk (os.walk calls os.path.islink) and resolve() see the truth.
            frame = sys._getframe(1)
            while frame is not None and frame.f_code.co_filename == mock.__file__:
                frame = frame.f_back
            caller = frame.f_code.co_name if frame is not None else ""
            if Path(os.fsdecode(path)) == self.assets and caller == "walk_without_symlinks":
                lied.append(path)
                return os.stat(path)
            return real_lstat(path, *args, **kwargs)

        with mock.patch.object(gate.os, "lstat", side_effect=fake_lstat):
            self.expect_exit(1, "resolves outside the plugin root")
        self.assertEqual(len(lied), 1)

    def test_icon_is_directory_fails(self):
        (self.assets / "dir.png").mkdir()
        self.set_icon_value("./assets/dir.png")
        self.expect_exit(1, "is not a regular file")

    def test_non_regular_icon_is_never_opened(self):
        (self.assets / "dir.png").mkdir()
        os.mkfifo(self.assets / "fifo.png")
        real_open = os.open
        for name in ("dir.png", "fifo.png"):
            with self.subTest(name=name):
                calls = []

                def spy(path, *args, **kwargs):
                    calls.append(Path(os.fsdecode(path)))
                    return real_open(path, *args, **kwargs)

                self.set_icon_value(f"./assets/{name}")
                with mock.patch.object(gate.os, "open", side_effect=spy):
                    self.expect_exit(1, "is not a regular file")
                self.assertEqual([call for call in calls if call.suffix != ".json"], [])
                self.assertEqual(len(calls), 5)

    def test_final_symlink_missed_by_lstat_is_refused_by_open(self):
        (self.assets / "real.png").write_bytes(make_png(512, 512))
        os.symlink("real.png", self.assets / "link.png")
        self.set_icon_value("./assets/link.png")
        real_lstat = os.lstat
        target = self.assets / "link.png"

        def fake_lstat(path, *args, **kwargs):
            if Path(os.fsdecode(path)) == target:
                return os.stat(path)
            return real_lstat(path, *args, **kwargs)

        with mock.patch.object(gate.os, "lstat", side_effect=fake_lstat):
            self.expect_exit(3, "icon file " + repr("./assets/link.png") + f" could not be read: [Errno {errno.ELOOP}]")

    def test_fifo_missed_by_lstat_does_not_stall_the_open(self):
        os.mkfifo(self.assets / "fifo.png")
        self.set_icon_value("./assets/fifo.png")
        regular = os.lstat(self.assets / "CL_icon.png")
        real_lstat = os.lstat
        target = self.assets / "fifo.png"

        def fake_lstat(path, *args, **kwargs):
            if Path(os.fsdecode(path)) == target:
                return regular
            return real_lstat(path, *args, **kwargs)

        def on_alarm(signum, frame):
            raise StalledOpen("the open of a FIFO blocked")

        previous = signal.signal(signal.SIGALRM, on_alarm)
        signal.alarm(5)
        try:
            with mock.patch.object(gate.os, "lstat", side_effect=fake_lstat):
                self.expect_exit(1, "is not a regular file")
        finally:
            signal.alarm(0)
            signal.signal(signal.SIGALRM, previous)

    def test_fstat_non_regular_fails(self):
        fifo_mode = os.stat_result((0o010644, 0, 0, 1, 0, 0, 100, 0, 0, 0))
        with self.scoped_io(fstat_result=fifo_mode) as attempts:
            self.expect_exit(1, "field icon: icon path " + repr("./assets/CL_icon.png") + " is not a regular file")
        self.assertEqual(len(attempts), 1)

    def test_fstat_oserror_fails_closed(self):
        with self.scoped_io(fstat_error=OSError(5, "Input/output error")):
            self.expect_exit(3, "field icon: icon file " + repr("./assets/CL_icon.png") + " could not be read")

    def test_icon_component_not_directory_fails(self):
        self.set_icon_value("./assets/CL_icon.png/inner.png")
        self.expect_exit(1, "is not a regular file")

    def test_icon_open_oserror_fails_closed(self):
        with self.scoped_io(open_error=PermissionError(13, "Permission denied")) as attempts:
            self.expect_exit(3, "field icon: icon file " + repr("./assets/CL_icon.png") + " could not be read")
        self.assertEqual(len(attempts), 1)

    def test_icon_read_oserror_fails_closed(self):
        with self.scoped_io(read_error=OSError(5, "Input/output error")):
            self.expect_exit(3, "field icon: icon file " + repr("./assets/CL_icon.png") + " could not be read")

    def test_icon_lstat_oserror_fails_closed(self):
        real_lstat = os.lstat

        def fake_lstat(path, *args, **kwargs):
            if Path(path).name == "CL_icon.png":
                raise PermissionError(13, "Permission denied", str(path))
            return real_lstat(path, *args, **kwargs)

        with mock.patch.object(gate.os, "lstat", side_effect=fake_lstat):
            self.expect_exit(3, "could not be inspected")

    def test_icon_lstat_io_error_fails_closed(self):
        real_lstat = os.lstat

        def fake_lstat(path, *args, **kwargs):
            if Path(path).name == "CL_icon.png":
                raise OSError(errno.EIO, "Input/output error", str(path))
            return real_lstat(path, *args, **kwargs)

        with mock.patch.object(gate.os, "lstat", side_effect=fake_lstat):
            self.expect_exit(3, "icon path " + repr("./assets/CL_icon.png") + " could not be inspected: [Errno 5]")

    def test_file_changed_during_read_fails_closed(self):
        with self.scoped_io(read_result=b""):
            self.expect_exit(3, "changed while it was read")

    def test_icon_read_is_bounded(self):
        # A file that grows without end is read to MAX_ICON_BYTES + 1 bytes at most,
        # in blocks of at most READ_BLOCK, and then refused as changed.
        sizes = []
        with self.scoped_io(read_sizes=sizes) as attempts:
            self.expect_exit(
                3, "field icon: icon file " + repr("./assets/CL_icon.png") + " changed while it was read"
            )
        self.assertEqual(len(attempts), 1)
        self.assertEqual(sum(sizes), 2000001)
        self.assertEqual(len(sizes), 31)
        self.assertEqual(max(sizes), 65536)
        self.assertEqual(sizes[-1], 2000001 - 30 * 65536)

    def test_icon_read_requests_one_byte_past_the_limit(self):
        # A file that has grown to exactly MAX_ICON_BYTES bytes is read on to
        # MAX_ICON_BYTES + 1: the last request asks for the one byte past the limit,
        # finds the end of the file, and the read is refused as changed.
        sizes = []
        with self.scoped_io(read_sizes=sizes, read_budget=gate.MAX_ICON_BYTES):
            self.expect_exit(
                3, "field icon: icon file " + repr("./assets/CL_icon.png") + " changed while it was read"
            )
        self.assertEqual(sizes, [65536] * 30 + [2000001 - 30 * 65536, 1])

    def test_icon_resolve_failure_fails_closed(self):
        icon = self.assets / "CL_icon.png"
        plugin_root = self.root / "cleanlanguage"
        for target in (icon, plugin_root):
            for error in (OSError(errno.ELOOP, "Too many levels of symbolic links"),
                          RuntimeError("Symlink loop from " + repr(str(target)))):
                with self.subTest(target=target.name, error=type(error).__name__):
                    with self.resolve_raising(target, error):
                        self.expect_exit(
                            3,
                            "field icon: icon path " + repr("./assets/CL_icon.png")
                            + f" could not be resolved: {error}",
                        )

    def test_repository_root_resolve_failure_fails_closed(self):
        for error in (OSError(errno.EACCES, "Permission denied"), RuntimeError("Symlink loop")):
            with self.subTest(error=type(error).__name__):
                with self.resolve_raising(self.root, error):
                    err = self.expect_exit(3, f"the repository root could not be resolved: {error}")
                self.assertEqual(err, f"check-manifest-icon: the repository root could not be resolved: {error}\n")

    def test_empty_file_fails(self):
        self.set_icon("CL_icon.png", b"")
        self.expect_exit(1, "is empty")

    def test_size_at_limit_fails(self):
        self.set_icon("CL_icon.png", padded_png(gate.MAX_ICON_BYTES))
        self.expect_exit(1, f"is {gate.MAX_ICON_BYTES} bytes; it must be under 2 MB (2000000 bytes)")

    # Signature and extension (I1, I2).

    def test_foreign_signatures_fail(self):
        for data in (b"GIF89a" + bytes(20), b"RIFF\x00\x00\x00\x00WEBPVP8 ",
                     b"<svg xmlns=\"http://www.w3.org/2000/svg\"/>", b"\x89PNG\r\n",
                     b"\xff\xd8\x00" + bytes(20)):
            with self.subTest(data=data[:8]):
                self.set_icon("CL_icon.png", data)
                self.expect_exit(1, "is neither PNG nor JPEG by file signature")

    def test_extension_mismatch_fails(self):
        self.set_icon("CL_icon.png", make_jpeg(512, 512))
        self.expect_exit(1, "has extension " + repr(".png") + ", which does not match its JPEG signature")
        self.set_icon("icon.jpg", make_png(512, 512))
        self.expect_exit(1, "has extension " + repr(".jpg") + ", which does not match its PNG signature")
        self.set_icon("noext", make_png(512, 512))
        self.expect_exit(1, "does not match its PNG signature")

    # PNG structure (I3).

    def test_png_truncated_mid_chunk_fails(self):
        data = make_png(512, 512)
        self.set_icon("CL_icon.png", data[:len(data) - 15])
        self.expect_exit(1, "is truncated")
        # One byte short: the chunk length check refuses it, not the bounded reader.
        self.set_icon("CL_icon.png", data[:len(data) - 1])
        self.expect_image_error(
            "CL_icon.png", "PNG", "chunk " + repr("IEND") + f" at offset {len(data) - 12} is truncated"
        )

    def test_png_truncated_chunk_header_fails(self):
        data = make_png(512, 512, with_iend=False) + b"\x00\x00\x00"
        self.set_icon("CL_icon.png", data)
        self.expect_exit(1, "chunk header at offset")
        # Seven bytes, one short of a chunk header.
        head = make_png(512, 512, with_iend=False)
        self.set_icon("CL_icon.png", head + bytes(7))
        self.expect_image_error("CL_icon.png", "PNG", f"chunk header at offset {len(head)} is truncated")

    def test_png_bad_crc_fails(self):
        for chunk_type in (b"IHDR", b"IDAT"):
            with self.subTest(chunk=chunk_type):
                self.set_icon("CL_icon.png", make_png(512, 512, corrupt_crc_of=chunk_type))
                self.expect_exit(1, "bad CRC")

    def test_png_bad_chunk_type_fails(self):
        # 0x40, 0x5B, 0x60 and 0x7B lie just outside the two letter ranges.
        for chunk_type in (b"ab1d", b"ab@d", b"ab[d", b"ab`d", b"ab{d"):
            with self.subTest(chunk=chunk_type):
                self.set_icon("CL_icon.png", make_png(512, 512, before_idat=((chunk_type, b""),)))
                self.expect_exit(1, "is not four ASCII letters")

    def test_png_oversized_chunk_length_fails(self):
        data = make_png(512, 512, with_iend=False) + struct.pack(">I", 2**31) + b"tEXt"
        self.set_icon("CL_icon.png", data)
        self.expect_exit(1, "above 2**31 - 1")
        # Exactly 2**31 - 1 passes the length check and is refused as truncated.
        head = make_png(512, 512, with_iend=False)
        self.set_icon("CL_icon.png", head + struct.pack(">I", gate.MAX_U31) + b"tEXt")
        self.expect_image_error(
            "CL_icon.png", "PNG", "chunk " + repr("tEXt") + f" at offset {len(head)} is truncated"
        )

    def test_png_first_chunk_not_ihdr_fails(self):
        self.set_icon("CL_icon.png", make_png(512, 512, first_chunk=(b"CgBI", b"\x50\x00\x20\x06")))
        self.expect_exit(1, "first chunk is " + repr("CgBI") + ", not IHDR")

    def test_png_ihdr_wrong_length_fails(self):
        self.set_icon("CL_icon.png", make_png(512, 512, ihdr_length=12))
        self.expect_exit(1, "IHDR length is 12, not 13")

    def test_png_zero_dimension_fails(self):
        for width, height in ((0, 512), (512, 0), (0, 0)):
            with self.subTest(width=width, height=height):
                self.set_icon("CL_icon.png", make_png(width, height))
                self.expect_image_error("CL_icon.png", "PNG", "width or height is 0")

    def test_png_dimension_above_u31_fails(self):
        for width, height in ((2**31, 2**31), (512, 2**31), (2**31, 512), (2**32 - 1, 512)):
            with self.subTest(width=width, height=height):
                self.set_icon("CL_icon.png", make_png(width, height))
                self.expect_image_error("CL_icon.png", "PNG", "width or height is above 2**31 - 1")

    def test_png_dimension_at_u31_reaches_the_side_bounds(self):
        # 2**31 - 1 passes the IHDR range check and is refused by the side bounds.
        self.set_icon("CL_icon.png", make_png(gate.MAX_U31, gate.MAX_U31))
        self.expect_exit(1, "2147483647 x 2147483647 pixels; each side must be 512 to 2048")

    def test_png_missing_iend_fails(self):
        self.set_icon("CL_icon.png", make_png(512, 512, with_iend=False))
        self.expect_exit(1, "no IEND chunk")

    def test_png_trailing_bytes_fails(self):
        self.set_icon("CL_icon.png", make_png(512, 512, trailing=b"junk"))
        self.expect_exit(1, "4 bytes follow IEND")

    def test_png_no_idat_fails(self):
        self.set_icon("CL_icon.png", make_png(512, 512, with_idat=False))
        self.expect_exit(1, "no IDAT chunk before IEND")

    def test_png_bad_depth_colour_pair_fails(self):
        valid = {0: {1, 2, 4, 8, 16}, 2: {8, 16}, 3: {1, 2, 4, 8}, 4: {8, 16}, 6: {8, 16}}
        for colour in range(8):
            for depth in (0, 1, 2, 3, 4, 8, 16, 32):
                if depth in valid.get(colour, set()):
                    continue
                with self.subTest(depth=depth, colour=colour):
                    self.set_icon("CL_icon.png", make_png(512, 512, depth=depth, colour=colour))
                    self.expect_exit(1, f"bit depth {depth} and colour type {colour} are not a valid pair")

    def test_png_valid_depth_colour_pairs_pass(self):
        valid = {0: {1, 2, 4, 8, 16}, 2: {8, 16}, 3: {1, 2, 4, 8}, 4: {8, 16}, 6: {8, 16}}
        for colour, depths in valid.items():
            for depth in sorted(depths):
                with self.subTest(depth=depth, colour=colour):
                    extra = ((b"PLTE", bytes(3)),) if colour == 3 else ()
                    self.set_icon("CL_icon.png", make_png(512, 512, depth=depth, colour=colour, before_idat=extra))
                    self.expect_pass()

    def test_png_bad_methods_fail(self):
        for index, needle in ((10, "compression method 1 is not 0"),
                              (11, "filter method 1 is not 0"),
                              (12, "interlace method 2 is not 0 or 1")):
            with self.subTest(needle=needle):
                fields = [512, 512, 8, 6, 0, 0, 0]
                fields[index - 6] = 2 if index == 12 else 1
                ihdr = struct.pack(">IIBBBBB", *fields)
                data = gate.PNG_SIGNATURE + png_chunk(b"IHDR", ihdr)
                data += png_chunk(b"IDAT", zlib.compress(b"")) + png_chunk(b"IEND", b"")
                self.set_icon("CL_icon.png", data)
                self.expect_exit(1, needle)

    def test_png_iend_with_payload_fails(self):
        data = png_from(png_chunk(b"IHDR", ihdr_payload(512, 512)), IDAT, png_chunk(b"IEND", b"hostile"))
        self.set_icon("CL_icon.png", data)
        self.expect_exit(1, "IEND length is 7, not 0")

    def test_png_second_ihdr_fails(self):
        self.set_icon("CL_icon.png", make_png(512, 512, before_idat=((b"IHDR", ihdr_payload(100, 200)),)))
        self.expect_exit(1, "a second IHDR chunk appears at offset 33")

    def test_png_unknown_critical_chunk_fails(self):
        for chunk_type in (b"ZZZZ", b"CgBI", b"Idat", b"Aaaa"):
            with self.subTest(chunk=chunk_type):
                self.set_icon("CL_icon.png", make_png(512, 512, before_idat=((chunk_type, b""),)))
                self.expect_exit(1, "unknown critical chunk " + repr(chunk_type.decode("ascii")))

    def test_png_critical_set_is_exact(self):
        self.assertEqual(gate.PNG_CRITICAL, frozenset({"IHDR", "PLTE", "IDAT", "IEND"}))

    def test_png_critical_set_governs_the_refusal(self):
        # The unknown-critical refusal reads PNG_CRITICAL: a type dropped from the set
        # is refused as unknown, and a type added to it is no longer refused.
        plte = make_png(512, 512, colour=2, before_idat=((b"PLTE", bytes(3)),))
        for critical, data, chunk_type in (
            (gate.PNG_CRITICAL - {"PLTE"}, plte, "PLTE"),
            (gate.PNG_CRITICAL - {"IDAT"}, make_png(512, 512), "IDAT"),
            (frozenset(), make_png(512, 512), "IHDR"),
        ):
            with self.subTest(chunk=chunk_type):
                self.set_icon("CL_icon.png", data)
                with mock.patch.object(gate, "PNG_CRITICAL", critical):
                    self.expect_exit(1, "unknown critical chunk " + repr(chunk_type))
        self.set_icon("CL_icon.png", make_png(512, 512, before_idat=((b"ZZZZ", b""),)))
        self.expect_exit(1, "unknown critical chunk " + repr("ZZZZ"))
        with mock.patch.object(gate, "PNG_CRITICAL", gate.PNG_CRITICAL | {"ZZZZ"}):
            self.expect_pass()

    def test_png_palette_without_plte_fails(self):
        self.set_icon("CL_icon.png", make_png(512, 512, colour=3))
        self.expect_exit(1, "colour type 3 has no PLTE chunk before IDAT")

    def test_png_valid_palettes_pass(self):
        for depth, colour, entries in ((8, 3, 256), (1, 3, 2), (8, 2, 16), (8, 6, 1)):
            with self.subTest(depth=depth, colour=colour, entries=entries):
                plte = ((b"PLTE", bytes(3 * entries)),)
                self.set_icon("CL_icon.png", make_png(512, 512, depth=depth, colour=colour, before_idat=plte))
                self.expect_pass()

    def test_png_plte_rules_fail(self):
        ihdr3 = png_chunk(b"IHDR", ihdr_payload(512, 512, colour=3))
        ihdr2 = png_chunk(b"IHDR", ihdr_payload(512, 512, colour=2))
        plte = png_chunk(b"PLTE", bytes(3))
        cases = (
            (make_png(512, 512, colour=0, before_idat=((b"PLTE", bytes(3)),)),
             "colour type 0 must not carry a PLTE chunk"),
            (make_png(512, 512, colour=4, before_idat=((b"PLTE", bytes(3)),)),
             "colour type 4 must not carry a PLTE chunk"),
            (make_png(512, 512, colour=3, before_idat=((b"PLTE", bytes(4)),)),
             "PLTE length 4 is not a multiple of 3 from 3 to 768"),
            (make_png(512, 512, colour=3, before_idat=((b"PLTE", b""),)),
             "PLTE length 0 is not a multiple of 3 from 3 to 768"),
            (make_png(512, 512, colour=3, before_idat=((b"PLTE", bytes(771)),)),
             "PLTE length 771 is not a multiple of 3 from 3 to 768"),
            (make_png(512, 512, depth=1, colour=3, before_idat=((b"PLTE", bytes(9)),)),
             "PLTE has 3 entries, more than bit depth 1 can index"),
            (png_from(ihdr3, plte, plte, IDAT, IEND), "a second PLTE chunk appears"),
            (png_from(ihdr2, IDAT, plte, IEND), "follows IDAT"),
        )
        for data, needle in cases:
            with self.subTest(needle=needle):
                self.set_icon("CL_icon.png", data)
                self.expect_exit(1, needle)

    def test_png_idat_not_consecutive_fails(self):
        ihdr = png_chunk(b"IHDR", ihdr_payload(512, 512))
        data = png_from(ihdr, IDAT, png_chunk(b"tEXt", b"a\x00b"), IDAT, IEND)
        self.set_icon("CL_icon.png", data)
        self.expect_exit(1, "is not consecutive with the earlier IDAT")

    def test_png_consecutive_idat_pass(self):
        ihdr = png_chunk(b"IHDR", ihdr_payload(512, 512))
        self.set_icon("CL_icon.png", png_from(ihdr, IDAT, IDAT, IDAT, IEND))
        self.expect_pass()

    # JPEG structure (I4).

    def test_jpeg_sos_before_sof_fails(self):
        pre = (jpeg_segment(0xDA, bytes([1, 1, 0, 0, 63, 0])),)
        self.set_icon("icon.jpg", make_jpeg(512, 512, pre=pre))
        self.expect_exit(1, "scan data (SOS) begins before any frame header")

    def test_jpeg_truncated_segment_fails(self):
        self.set_icon("icon.jpg", b"\xff\xd8\xff\xdb\x00\x50" + bytes(10))
        self.expect_exit(1, "segment at offset 2 is truncated")
        # One byte short of its declared length.
        self.set_icon("icon.jpg", b"\xff\xd8\xff\xdb\x00\x05" + bytes(2))
        self.expect_image_error("icon.jpg", "JPEG", "segment at offset 2 is truncated")

    def test_jpeg_truncated_length_fails(self):
        self.set_icon("icon.jpg", b"\xff\xd8\xff\xdb\x00")
        self.expect_exit(1, "segment at offset 2 is truncated")

    def test_jpeg_segment_length_below_two_fails(self):
        self.set_icon("icon.jpg", b"\xff\xd8\xff\xdb\x00\x01" + make_jpeg(512, 512)[2:])
        self.expect_exit(1, "segment length 1 at offset 2 is below 2")

    def test_jpeg_dnl_height_zero_fails(self):
        self.set_icon("icon.jpg", make_jpeg(512, 0))
        self.expect_exit(1, "height 0 (DNL)")

    def test_jpeg_width_zero_fails(self):
        self.set_icon("icon.jpg", make_jpeg(0, 512))
        self.expect_exit(1, "frame header declares width 0")

    def test_jpeg_zero_components_fails(self):
        self.set_icon("icon.jpg", make_jpeg(512, 512, components=0))
        self.expect_exit(1, "frame header declares 0 components")

    def test_jpeg_short_frame_header_fails(self):
        short = jpeg_segment(0xC0, struct.pack(">BHHB", 8, 512, 512, 3) + bytes(3))
        self.set_icon("icon.jpg", b"\xff\xd8" + short + b"\xff\xd9")
        self.expect_image_error("icon.jpg", "JPEG", "frame header at offset 2 is too short for 3 components")
        short = jpeg_segment(0xC0, struct.pack(">BHHB", 8, 512, 512, 3) + bytes(7))
        self.set_icon("icon.jpg", b"\xff\xd8" + short + b"\xff\xd9")
        self.expect_image_error("icon.jpg", "JPEG", "frame header at offset 2 is too short for 3 components")
        # One byte short of the component table, followed by a valid scan.
        table = bytes([1, 0x11, 0, 2, 0x11, 0, 3, 0x11])
        short = jpeg_segment(0xC0, struct.pack(">BHHB", 8, 512, 512, 3) + table)
        self.set_icon("icon.jpg", b"\xff\xd8" + short + SOS + b"\xff\xd9")
        self.expect_image_error("icon.jpg", "JPEG", "frame header at offset 2 is too short for 3 components")
        # A frame header shorter than its fixed fields, followed by more bytes or at
        # the end of the file, is refused by the length check with a gate message.
        for data in (b"\xff\xd8" + jpeg_segment(0xC0, bytes(4)) + b"\xff\xd9",
                     b"\xff\xd8" + jpeg_segment(0xC0, bytes(4)),
                     b"\xff\xd8" + jpeg_segment(0xC0, bytes(5)),
                     b"\xff\xd8" + jpeg_segment(0xC2, b"")):
            with self.subTest(data=data):
                self.set_icon("icon.jpg", data)
                self.expect_image_error("icon.jpg", "JPEG", "frame header at offset 2 is too short")

    def test_bounded_readers_refuse_reads_past_their_structure(self):
        # I7: the second layer under every length check in both parsers.
        data = bytes(range(10))
        self.assertEqual(gate.read_struct(">H", data, 8, 10), (0x0809,))
        self.assertEqual(gate.read_struct(">BHHB", data, 0, 6), (0, 0x0102, 0x0304, 5))
        self.assertEqual(gate.read_byte(data, 9, 10), 9)
        self.assertEqual(gate.read_byte(data, 0, 1), 0)
        for start, limit in ((9, 10), (4, 5), (9, 20), (-1, 10), (-2, 10), (10, 30)):
            with self.subTest(reader="read_struct", start=start, limit=limit):
                with self.assertRaises(gate.ImageError) as caught:
                    gate.read_struct(">H", data, start, limit)
                self.assertEqual(
                    str(caught.exception), f"a 2-byte field at offset {start} reads past the end of its structure"
                )
        for index, limit in ((10, 10), (5, 5), (10, 20), (-1, 10), (0, 0)):
            with self.subTest(reader="read_byte", index=index, limit=limit):
                with self.assertRaises(gate.ImageError) as caught:
                    gate.read_byte(data, index, limit)
                self.assertEqual(str(caught.exception), f"the byte at offset {index} lies past the end of its structure")

    def test_jpeg_garbage_after_soi_fails(self):
        self.set_icon("icon.jpg", b"\xff\xd8\xff\x01\x41\x42" + bytes(20))
        self.expect_exit(1, "byte at offset 4 is not a marker prefix")
        # One byte left after a segment, and it is not a marker prefix.
        self.set_icon("icon.jpg", SOI + jpeg_segment(0xE0, b"JFIF\x00") + b"\x41")
        self.expect_image_error("icon.jpg", "JPEG", "byte at offset 11 is not a marker prefix")

    def test_jpeg_marker_zero_fails(self):
        self.set_icon("icon.jpg", b"\xff\xd8\xff\x00" + bytes(20))
        self.expect_exit(1, "marker 0x00 at offset 2 is not valid")

    def test_jpeg_second_soi_fails(self):
        self.set_icon("icon.jpg", b"\xff\xd8" + make_jpeg(512, 512))
        self.expect_exit(1, "a second SOI appears before the frame header")

    def test_jpeg_eoi_before_sof_fails(self):
        self.set_icon("icon.jpg", b"\xff\xd8\xff\xd9")
        self.expect_exit(1, "EOI reached before any frame header")

    def test_jpeg_ends_before_frame_header_fails(self):
        for data in (b"\xff\xd8" + jpeg_segment(0xE0, b"JFIF\x00"), b"\xff\xd8\xff\xff"):
            with self.subTest(data=data):
                self.set_icon("icon.jpg", data)
                self.expect_exit(1, "file ends before any frame header")

    def test_jpeg_dht_not_mistaken_for_sof(self):
        dht = jpeg_segment(0xC4, frame_payload(512, 512))
        self.set_icon("icon.jpg", make_jpeg(300, 300, pre=(dht,)))
        self.expect_exit(1, "300 x 300 pixels; each side must be 512 to 2048")

    def test_jpeg_non_frame_markers_skipped(self):
        for marker in (0xC8, 0xCC):
            with self.subTest(marker=marker):
                decoy = jpeg_segment(marker, frame_payload(512, 512))
                self.set_icon("icon.jpg", make_jpeg(300, 300, pre=(decoy,)))
                self.expect_exit(1, "300 x 300 pixels")

    def test_jpeg_supported_frame_markers_accepted(self):
        for marker in (0xC0, 0xC1, 0xC2):
            with self.subTest(marker=hex(marker)):
                self.set_icon("icon.jpg", make_jpeg(512, 512, sof=marker))
                self.expect_pass()

    def test_jpeg_unsupported_processes_refused_by_name(self):
        # Repository policy: only SOF0, SOF1 and SOF2, the processes web clients are
        # expected to render, are accepted; every other frame marker is refused by name.
        names = {
            0xC3: "SOF3, lossless",
            0xC5: "SOF5, differential sequential",
            0xC6: "SOF6, differential progressive",
            0xC7: "SOF7, differential lossless",
            0xC9: "SOF9, extended sequential, arithmetic coding",
            0xCA: "SOF10, progressive, arithmetic coding",
            0xCB: "SOF11, lossless, arithmetic coding",
            0xCD: "SOF13, differential sequential, arithmetic coding",
            0xCE: "SOF14, differential progressive, arithmetic coding",
            0xCF: "SOF15, differential lossless, arithmetic coding",
        }
        frame = jpeg_segment(0xC0, frame_payload(512, 512))
        for marker, name in names.items():
            for label, data, offset in (
                ("first", make_jpeg(512, 512, sof=marker), 2),
                ("selectors 4 and 5", table_jpeg(marker, (0x45, 0x55, 0x55)), 2),
                ("truncated", SOI + bytes([0xFF, marker]), 2),
                ("after SOF0", SOI + frame + jpeg_segment(marker, frame_payload(512, 512)) + SOS, 21),
            ):
                with self.subTest(marker=hex(marker), case=label):
                    self.set_icon("icon.jpg", data)
                    self.expect_image_error(
                        "icon.jpg", "JPEG",
                        f"frame marker 0x{marker:02X} at offset {offset} ({name}) is an unsupported "
                        "JPEG process; only SOF0, SOF1, and SOF2 are accepted",
                    )

    def test_jpeg_frame_marker_set_is_exact(self):
        self.assertEqual(set(gate.SOF_MARKERS), {0xC0, 0xC1, 0xC2})
        self.assertEqual(set(gate.UNSUPPORTED_SOF), {0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF})

    def test_jpeg_ends_after_frame_header_fails(self):
        frame = jpeg_segment(0xC0, frame_payload(512, 512))
        for data in (SOI + frame, SOI + frame + jpeg_segment(0xC4, bytes(21)),
                     make_jpeg(512, 512, with_sos=False, with_eoi=False), SOI + frame + b"\xff"):
            with self.subTest(size=len(data)):
                self.set_icon("icon.jpg", data)
                self.expect_exit(1, "file ends before any scan (SOS)")

    def test_jpeg_eoi_before_sos_fails(self):
        self.set_icon("icon.jpg", make_jpeg(512, 512, with_sos=False))
        self.expect_exit(1, "EOI reached before any scan (SOS)")

    def test_jpeg_invalid_precision_fails(self):
        for marker, precision in ((0xC0, 0), (0xC0, 12), (0xC0, 16), (0xC1, 0), (0xC1, 16),
                                  (0xC2, 0), (0xC2, 16), (0xC2, 255)):
            with self.subTest(marker=hex(marker), precision=precision):
                self.set_icon("icon.jpg", make_jpeg(512, 512, sof=marker, precision=precision))
                self.expect_exit(
                    1, f"sample precision {precision} is not valid for frame marker 0x{marker:02X}"
                )

    def test_jpeg_minimal_frame_with_zero_precision_fails(self):
        data = SOI + jpeg_segment(0xC0, struct.pack(">BHHB", 0, 512, 512, 1) + bytes([1, 0x11, 0]))
        self.assertEqual(len(data), 15)
        self.set_icon("icon.jpg", data)
        self.expect_exit(1, "sample precision 0 is not valid for frame marker 0xC0")

    def test_jpeg_valid_precisions_pass(self):
        for marker, precision in ((0xC0, 8), (0xC1, 8), (0xC1, 12), (0xC2, 8), (0xC2, 12)):
            with self.subTest(marker=hex(marker), precision=precision):
                self.set_icon("icon.jpg", make_jpeg(512, 512, sof=marker, precision=precision))
                self.expect_pass()

    def test_jpeg_second_frame_header_fails(self):
        frame = jpeg_segment(0xC0, frame_payload(512, 512))
        self.set_icon("icon.jpg", SOI + frame + frame + SOS + b"\xff\xd9")
        self.expect_exit(1, "a second frame header at offset 21 appears before the first scan (SOS)")

    def test_jpeg_markers_after_frame_header_fail(self):
        frame = jpeg_segment(0xC0, frame_payload(512, 512))
        for tail, needle in (
            (b"\xff\xd8" + SOS, "a second SOI appears before the first scan (SOS)"),
            (b"\xff\x00" + SOS, "marker 0x00 at offset 21 is not valid before the first scan (SOS)"),
            (b"\x41" + SOS, "byte at offset 21 is not a marker prefix"),
        ):
            with self.subTest(needle=needle):
                self.set_icon("icon.jpg", SOI + frame + tail)
                self.expect_exit(1, needle)

    def test_jpeg_duplicate_frame_identifiers_fail(self):
        frame = jpeg_segment(0xC0, frame_payload(512, 512, identifiers=(1, 1, 2)))
        self.set_icon("icon.jpg", SOI + frame + SOS + b"\xff\xd9")
        self.expect_exit(1, "frame header declares a component identifier twice")

    def test_jpeg_bad_scan_header_fails(self):
        frame = jpeg_segment(0xC0, frame_payload(512, 512))
        for scan, needle in (
            (jpeg_segment(0xDA, b""), "scan header at offset 21 is too short"),
            (jpeg_segment(0xDA, bytes([1])), "scan header at offset 21 has length 3, not 8 for 1 components"),
            (jpeg_segment(0xDA, bytes([0, 0, 63, 0])), "scan header declares 0 components, not 1 to 4"),
            (jpeg_segment(0xDA, bytes([5] + [1, 0] * 5 + [0, 63, 0])),
             "scan header declares 5 components, not 1 to 4"),
            (jpeg_segment(0xDA, bytes([1, 1, 0, 0, 63, 0, 0])),
             "scan header at offset 21 has length 9, not 8 for 1 components"),
            (jpeg_segment(0xDA, bytes([1, 9, 0, 0, 63, 0])),
             "scan header names component 9, which the frame header does not declare"),
            (jpeg_segment(0xDA, bytes([2, 1, 0, 1, 0, 0, 63, 0])), "scan header names a component twice"),
        ):
            with self.subTest(needle=needle):
                self.set_icon("icon.jpg", SOI + frame + scan + b"\x00\xff\xd9")
                self.expect_exit(1, needle)

    def test_jpeg_scan_table_selectors_out_of_range_fail(self):
        # ITU-T T.81 Table B.3: SOF0 0 to 1; SOF1 and SOF2 0 to 3.
        for sof, tables, component, dc, ac, dc_max, ac_max in (
            (0xC0, (0x20,), 1, 2, 0, 1, 1),
            (0xC0, (0x02,), 1, 0, 2, 1, 1),
            (0xC0, (0xFF,), 1, 15, 15, 1, 1),
            (0xC0, (0x00, 0x11, 0x12), 3, 1, 2, 1, 1),
            (0xC1, (0x40,), 1, 4, 0, 3, 3),
            (0xC1, (0x04,), 1, 0, 4, 3, 3),
            (0xC2, (0x04,), 1, 0, 4, 3, 3),
            (0xC2, (0x33, 0x44), 2, 4, 4, 3, 3),
            (0xC2, (0x40,), 1, 4, 0, 3, 3),
        ):
            with self.subTest(sof=hex(sof), tables=tables):
                self.set_icon("icon.jpg", table_jpeg(sof, tables))
                self.expect_exit(
                    1,
                    f"scan header gives component {component} DC table {dc} and AC table "
                    f"{ac}; frame marker 0x{sof:02X} allows DC 0 to {dc_max} and AC 0 to {ac_max}",
                )

    def test_jpeg_scan_table_selectors_in_range_pass(self):
        for sof, tables in (
            (0xC0, (0x00, 0x11, 0x11)),
            (0xC0, (0x10, 0x01)),
            (0xC1, (0x33,)),
            (0xC1, (0x30, 0x03)),
            (0xC2, (0x30, 0x03)),
            (0xC2, (0x33, 0x22, 0x11)),
        ):
            with self.subTest(sof=hex(sof), tables=tables):
                self.set_icon("icon.jpg", table_jpeg(sof, tables))
                self.expect_pass()

    def test_jpeg_four_component_scan_passes(self):
        # The scan component count is 1 to 4 inclusive.
        frame = jpeg_segment(0xC0, frame_payload(512, 512, components=4))
        scan = jpeg_segment(0xDA, bytes([4, 1, 0, 2, 0x11, 3, 0x11, 4, 0x11, 0, 63, 0]))
        self.set_icon("icon.jpg", SOI + frame + scan + b"\xff\xd9")
        self.assertIn("is a JPEG of 512 x 512 pixels", self.expect_pass())

    def test_jpeg_scan_table_selector_limits_are_exact(self):
        self.assertEqual(gate.SOS_TABLE_SELECTORS, {0xC0: (1, 1), 0xC1: (3, 3), 0xC2: (3, 3)})
        self.assertEqual(
            gate.SOF_PRECISIONS,
            {0xC0: frozenset({8}), 0xC1: frozenset({8, 12}), 0xC2: frozenset({8, 12})},
        )

    def test_jpeg_segments_between_frame_and_scan_are_skipped(self):
        frame = jpeg_segment(0xC0, frame_payload(512, 512))
        between = (
            jpeg_segment(0xC4, b"\x00\xff\xc0\x00\x11\x08\x00\x64\x00\x64\xff\xda" + bytes(9)),
            jpeg_segment(0xDB, bytes(65)),
            jpeg_segment(0xDD, b"\x00\x10"),
            jpeg_segment(0xFE, b"comment \xff\xd9"),
            b"\xff\xff",
        )
        scan = jpeg_segment(0xDA, bytes([3, 1, 0, 2, 0x11, 3, 0x11, 0, 63, 0]))
        self.set_icon("icon.jpg", SOI + frame + b"".join(between) + scan + b"\x12\x34\xff\xd9")
        self.assertIn("is a JPEG of 512 x 512 pixels", self.expect_pass())

    def test_jpeg_walk_stops_at_the_first_scan_header(self):
        # Residual 1: nothing after the first scan header is read.
        frame = jpeg_segment(0xC0, frame_payload(512, 512))
        for tail in (b"", b"\xff\xd8 not entropy data", b"\x00" * 7):
            with self.subTest(tail=tail):
                self.set_icon("icon.jpg", SOI + frame + SOS + tail)
                self.expect_pass()

    # Geometry (I5) and message shape.

    def test_not_square_fails(self):
        self.set_icon("CL_icon.png", make_png(512, 513))
        self.expect_exit(1, "512 x 513 pixels; it must be square")
        self.set_icon("icon.jpg", make_jpeg(600, 512))
        self.expect_exit(1, "600 x 512 pixels; it must be square")

    def test_too_small_fails(self):
        self.set_icon("CL_icon.png", make_png(511, 511))
        self.expect_exit(1, "each side must be 512 to 2048")

    def test_too_large_fails(self):
        self.set_icon("CL_icon.png", make_png(2049, 2049))
        self.expect_exit(1, "each side must be 512 to 2048")

    def test_message_names_manifest_and_field(self):
        self.set_icon("CL_icon.png", make_png(511, 511))
        err = self.expect_exit(1, "each side must be 512 to 2048")
        self.assertTrue(err.startswith(f"check-manifest-icon: {CLAUDE} field icon: "), err)


class WorkflowTextTest(unittest.TestCase):
    """The workflow file matches one pinned text, byte for byte."""

    WORKFLOW = Path(__file__).resolve().parent.parent / ".github" / "workflows" / "manifest-icon.yml"

    # The whole workflow file, byte for byte: any edit to the workflow, however
    # small, must update this text in the same change. A whole-file comparison
    # has no block boundary to miss, so a comment line, a blank line, a
    # duplicate key, or an escaped or re-quoted entry cannot hide from it.
    EXPECTED = """\
name: Manifest icon

# Validate every plugin manifest icon field, so a missing, unreadable, or
# out-of-bounds icon cannot reach main: each icon names an existing regular file
# inside the repository, reached without symlinks, a PNG or JPEG by file
# signature, square, 512 to 2048 pixels per side, and under 2 MB, failing closed
# on an unreadable or unparseable input. Structural, offline, and stdlib-only;
# also runs the gate tests. The pinned CLI validator (plugin-validate.yml) stays
# the authority on what Claude Code accepts; this gate is the repository floor.
#
# Neither trigger carries a paths filter, so this gate reports on every pull
# request and can be a required check: a path-filtered required check never
# reports on a pull request outside its paths and blocks the merge as
# forever-pending. On a push to main every path is an input: apart from the
# top-level .git entry and what lies in it, the gate refuses a symlink that its
# tree walk lists as a directory, wherever it lies and whatever its name;
# residual 4 in the docstring of tools/check-manifest-icon.py names the links
# that the walk lists as files. The walk does not refuse those as links; at a
# declared manifest, at a declared icon or at a directory on the way to one,
# the path checks refuse one as a symlink, or exit 3 where they cannot inspect
# it.

on:
  pull_request:
  push:
    branches:
      - main

permissions:
  contents: read

jobs:
  check:
    # A unique display name, so a required status check names this job alone
    # and no other workflow job called check can satisfy it.
    name: Manifest icon
    runs-on: ubuntu-latest
    steps:
      - name: Check out repository
        uses: actions/checkout@11d5960a326750d5838078e36cf38b85af677262 # v4.4.0
      - name: Run the manifest-icon tests
        shell: bash
        run: python3 -I tools/test-manifest-icon.py
      - name: Validate the manifest icons
        shell: bash
        run: python3 -I tools/check-manifest-icon.py
""".encode("ascii")

    def test_workflow_file_is_byte_exact(self):
        self.assertEqual(self.WORKFLOW.read_bytes(), self.EXPECTED)


if __name__ == "__main__":
    unittest.main()
