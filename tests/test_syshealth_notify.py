# SPDX-License-Identifier: MIT
import importlib.machinery
import importlib.util
import pathlib
import re
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
SCRIPT = str(pathlib.Path(__file__).parent.parent / "syshealth-notify")
loader = importlib.machinery.SourceFileLoader("syshealth_notify", SCRIPT)
app = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
loader.exec_module(app)

MOUNTS = """\
28 1 0:25 /root / rw,noatime shared:1 - btrfs /dev/nvme0n1p3 {root},ssd,subvol=/root
29 28 0:9 / /dev rw shared:2 - devtmpfs devtmpfs rw,mode=755
43 32 0:39 / /run/credentials/x ro,nosuid - tmpfs none ro,size=1024k
50 28 8:17 / /media/USB\\040stick rw - vfat /dev/sdb1 {usb},utf8
"""


class ClassifyTest(unittest.TestCase):
    def test_reported(self):
        for key, line in [
            ("fs", "BTRFS info (device sda1 state EA): forced readonly"),
            ("fs", "BTRFS: error (device sda1 state A) in __btrfs_free_extent:3423: errno=-117"),
            ("fs", "BTRFS warning (device sda1): csum failed root 5 ino 257 off 0"),
            ("fs", "EXT4-fs (sda1): Remounting filesystem read-only"),
            ("fs", "EXT4-fs error (device sda1): ext4_lookup:1785: inode #2: comm ls: bad entry"),
            ("fs", "WARNING: fs/btrfs/extent-tree.c:3422 at __btrfs_free_extent+0x7df/0x1000"),
            ("disk", "blk_update_request: I/O error, dev sda, sector 2048 op 0x0:(READ)"),
            ("disk", "nvme nvme0: I/O tag 5 (1005) QID 3 timeout, aborting"),
            ("hardware", "mce: [Hardware Error]: Machine check events logged"),
            ("kernel", "BUG: kernel NULL pointer dereference, address: 0000000000000008"),
            ("kernel", "INFO: task kworker/0:1:77 blocked for more than 122 seconds."),
        ]:
            with self.subTest(line):
                self.assertEqual(app.classify(line), key)

    def test_not_reported(self):
        for line in [
            "BTRFS info (device sda1): bdev /dev/sda1 errs: wr 0, rd 0, flush 0, corrupt 14, gen 2",
            "BTRFS info (device sda1): scrub: finished on devid 1 with status: 0",
            "MCE: In-kernel MCE decoding enabled.",
            "EDAC MC: Ver: 3.0.0",
            "nvme nvme0: D3 entry latency set to 8 seconds",
            "ACPI BIOS Error (bug): Failure creating named object [\\SMIB], AE_ALREADY_EXISTS",
            "traps: rustc[123] general protection fault ip:7f0 sp:7ff error:0 in librustc.so",
        ]:
            with self.subTest(line):
                self.assertIsNone(app.classify(line))

    def test_ignore(self):
        self.assertIsNone(app.classify("I/O error, dev sr0, sector 0", [re.compile("dev sr0")]))


class MountTest(unittest.TestCase):
    def test_transition(self):
        watcher = app.MountWatcher()
        self.assertEqual(watcher.check(MOUNTS.format(root="rw", usb="rw")), [])
        self.assertEqual(watcher.check(MOUNTS.format(root="ro", usb="rw")),
                         [("/", "/dev/nvme0n1p3")])
        self.assertEqual(watcher.check(MOUNTS.format(root="ro", usb="ro")),
                         [("/media/USB stick", "/dev/sdb1")])
        self.assertEqual(watcher.check(MOUNTS.format(root="ro", usb="ro")), [])

    def test_initial_state(self):
        self.assertEqual(app.MountWatcher().check(MOUNTS.format(root="rw", usb="ro")), [])
        self.assertEqual(len(app.MountWatcher().check(MOUNTS.format(root="ro", usb="rw"))), 1)

    def test_emergency_readonly(self):
        watcher = app.MountWatcher()
        watcher.check(MOUNTS.format(root="rw", usb="rw"))
        self.assertEqual(len(watcher.check(MOUNTS.format(root="rw,emergency_ro", usb="rw"))), 1)


class CounterTest(unittest.TestCase):
    def test_read(self):
        with tempfile.TemporaryDirectory() as root:
            for path, text in [("btrfs/abc/devinfo/1/error_stats", "write_errs 0\ncorruption_errs 3\n"),
                               ("ext4/sda1/errors_count", "2\n")]:
                file = pathlib.Path(root, path)
                file.parent.mkdir(parents=True)
                file.write_text(text)
            self.assertEqual(app.read_counters(root), {
                "btrfs/abc/1 write_errs": 0, "btrfs/abc/1 corruption_errs": 3, "ext4/sda1 errors": 2})

    def test_increase(self):
        self.assertEqual(app.increased({"a": 1, "b": 5}, {"a": 2, "b": 5, "new": 9}), ["a: 1 → 2"])
        self.assertEqual(app.increased({"a": 3}, {"a": 0}), [])


class NotifierTest(unittest.TestCase):
    def setUp(self):
        self.now, self.sent, self.result = 0, [], 7
        self.notifier = app.Notifier(self, clock=lambda: self.now)

    def notify(self, title, body, replaces):
        self.sent.append((title, body, replaces))
        return self.result

    def test_burst_is_grouped_and_limited(self):
        self.notifier.add("fs", "cause")
        self.notifier.add("fs", "consequence")
        self.assertTrue(self.notifier.flush())
        self.notifier.add("fs", "later")
        self.notifier.flush()
        self.assertEqual(len(self.sent), 1)
        self.assertIn("cause (+1 more)", self.sent[0][1])
        self.now = app.UPDATE_INTERVAL
        self.notifier.flush()
        self.assertEqual(len(self.sent), 2)
        self.assertEqual(self.sent[1][2], 7)
        self.assertIn("later (+2 more)", self.sent[1][1])

    def test_retry(self):
        self.result = None
        self.notifier.add("fs", "cause")
        self.assertFalse(self.notifier.flush())
        self.result = 7
        self.assertTrue(self.notifier.flush())
        self.assertEqual(len(self.sent), 2)

    def test_every_rule_has_a_message(self):
        self.assertLessEqual({key for key, _ in app.RULES}, set(app.MESSAGES))


class ReportTest(unittest.TestCase):
    def test_disk_copy_and_ram_fallback(self):
        with tempfile.TemporaryDirectory() as root:
            report = app.Report(f"{root}/ram", f"{root}/disk")
            path = report.append([("fs", "first")], ["[1.0] kernel line"])
            self.assertEqual(path, report.disk_path)
            report.disk_path = "/proc/not-writable/report.txt"
            path = report.append([("fs", "second")], [])
            self.assertEqual(path, report.ram_path)
            text = pathlib.Path(path).read_text()
            for expected in ("[fs] first", "[fs] second", "[1.0] kernel line"):
                self.assertIn(expected, text)


if __name__ == "__main__":
    unittest.main()
