"""Simulated ADB only. No USB device, raw disk or sudo access."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import luckfox_cma_v2 as tool


def stock():
    data = (
        b'\x63\x4c\x41\xac'
        b'blkdevparts=mmcblk1:32K(env),512K@32K(idblock),512K(uboot),'
        b'32M(boot),512M(oem),256M(userdata),6G(rootfs)\0'
        b'sys_bootargs= root=/dev/mmcblk1p7 rootfstype=ext4 rk_dma_heap_cma=24M\0'
        b'sd_parts=mmcblk0:16K@512(env),512K@32K(idblock),4M(uboot)\0'
    )
    return data.ljust(32768, b'\0')


class EnvironmentTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(directory.name)
        Path('env_backup.img').write_bytes(stock())
        self.files = {tool.DEV: stock()}
        self.writes = 0
        self.corrupt_stage = False
        self.corrupt_write = False
        mock = patch.object(tool, 'adb', self.adb)
        mock.start()
        self.addCleanup(mock.stop)

    def adb(self, operation, command, *args):
        if operation == 'pull':
            Path(args[0]).write_bytes(self.files[command])
            return b''
        if operation == 'push':
            self.files[args[0]] = b'bad' if self.corrupt_stage else Path(command).read_bytes()
            return b''
        self.assertEqual(operation, 'shell')
        if command == 'readlink':
            return b'/dev/mmcblk1p1\n'
        if command == 'cat':
            return b'64\n'
        if command == 'rm':
            return b''
        self.assertTrue(command.startswith('dd '))
        _, source, dest, *_ = command.split()
        contents = self.files[source[3:]]
        if dest[3:] == tool.DEV:
            self.writes += 1
            if self.corrupt_write:
                contents = b'bad'
        self.files[dest[3:]] = contents
        return b'64+0 records out\r\nLFCMA_OK\r\n'

    def test_hash_and_crc(self):
        original, modified = tool.images(stock())
        self.assertEqual(len(modified), 32768)
        self.assertEqual(modified[:4].hex(), '7488ced3')
        self.assertIn(b'rk_dma_heap_cma=8M\0', modified)
        with self.assertRaises(ValueError):
            tool.images(original[:-1] + b'x')

    def test_probe_never_writes_partition(self):
        tool.run('probe', Path.cwd())
        self.assertEqual(self.writes, 0)

    def test_round_trip(self):
        tool.run('apply', Path.cwd())
        self.assertEqual(self.files[tool.DEV], tool.images(stock())[1])
        tool.run('apply', Path.cwd())
        self.assertEqual(self.writes, 1)
        tool.run('restore', Path.cwd())
        self.assertEqual(self.files[tool.DEV], stock())
        self.assertEqual(self.writes, 2)

    def test_unknown_live_data(self):
        self.files[tool.DEV] = b'bad'
        with self.assertRaises(ValueError):
            tool.run('apply', Path.cwd())
        self.assertEqual(self.writes, 0)

    def test_bad_staging(self):
        self.corrupt_stage = True
        with self.assertRaises(ValueError):
            tool.run('apply', Path.cwd())
        self.assertEqual(self.writes, 0)

    def test_readback_error(self):
        self.corrupt_write = True
        with self.assertRaisesRegex(ValueError, 'Read-back differs'):
            tool.run('apply', Path.cwd())
