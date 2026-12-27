#!/usr/bin/env python3
"""Mac utility for this specific Luckfox Pico microSD environment.
Run in the firmware folder with env_backup.img. No arguments = offline check only.
"""
import argparse, hashlib, struct, subprocess, sys, zlib
from pathlib import Path
STOCK='77971aac65106491d7f33bd413464701a16b11615897d79bea35bf6b7b3224f9'
TEST='52e7c2d178b823f4bb082f662206767970c675636b91aa81227654f7902329c8'
DEV='/dev/mmcblk1p1'
def check(b,digest):
    if (len(b)!=32768 or hashlib.sha256(b).hexdigest()!=digest
            or b[:4]!=struct.pack('<I',zlib.crc32(b[4:]))):
        raise ValueError('Environment length, SHA-256 or CRC32 mismatch')
def images(b):
    check(b,STOCK)
    body=b[4:].replace(b'rk_dma_heap_cma=24M',b'rk_dma_heap_cma=8M',1).ljust(32764,b'\0')
    new=struct.pack('<I',zlib.crc32(body))+body
    check(new,TEST)
    return b,new
def adb(*args):
    return subprocess.check_output([str(Path.home()/'platform-tools/adb'),*args])
import tempfile,secrets
def run(mode,folder):
    original,new=images(Path('env_backup.img').read_bytes())
    print('Luckfox CMA v2 | Original and 8 MiB images verified.',flush=True)
    if mode=='check':
        print('Offline check only.')
        return
    prefix='/tmp/lfcma_'+secrets.token_hex(8)
    stage=prefix+'_stage.img'
    source=folder/'stage.img'
    paths=[]
    def shell(cmd):
        # Older adbd builds do not reliably propagate exit codes.
        out=adb('shell',cmd+' && echo LFCMA_OK')
        if not out.strip().endswith(b'LFCMA_OK'):
            raise ValueError('Board command failed: '+cmd+' '+
                             out.decode(errors='replace'))
    def pull(remote):
        dest=folder/(remote.split('/')[-1]+'.copy')
        adb('pull',remote,str(dest))
        return dest.read_bytes()
    def read_env():
        remote=prefix+'_'+str(len(paths))+'.img'
        paths.append(remote)
        shell('dd if='+DEV+' of='+remote+' bs=512 count=64')
        return pull(remote)
    if (adb('shell','readlink','/dev/block/by-name/env').strip()!=DEV.encode()
            or adb('shell','cat','/sys/class/block/mmcblk1p1/size').strip()!=b'64'):
        raise ValueError('Expected 64-sector env partition at '+DEV)
    paths.append(stage)
    writing=False
    try:
        current=read_env()
        if current not in (original,new):
            raise ValueError('Unexpected live environment')
        print('Live partition verified:', '24M' if current==original else '8M',flush=True)
        target=original if mode=='restore' else new
        if mode!='probe' and current==target:
            print('Already configured. No write needed.')
            return
        source.write_bytes(target)
        adb('push',str(source),stage)
        if pull(stage)!=target or read_env()!=current:
            raise ValueError('Staging or live recheck failed')
        if mode=='probe':
            print('ADB transfers verified. No partition written.')
            return
        print('Writing 32 KiB. Keep power connected.',flush=True)
        writing=True
        shell('dd if='+stage+' of='+DEV+' bs=512 count=64 && sync')
        if read_env()!=target:
            raise ValueError('Read-back differs')
        print('Read-back verified. Ready to reboot. CMA setting:',
              '24M' if mode=='restore' else '8M')
    except BaseException:
        print('Write unconfirmed. Keep power connected. Do not reboot.'
              if writing else 'No partition written.',file=sys.stderr)
        raise
    finally:
        try: adb('shell','rm','-f',*paths)
        except (OSError,subprocess.CalledProcessError): pass
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=('check','probe','apply','restore'),
                        nargs='?',default='check')
    try:
        with tempfile.TemporaryDirectory() as d:
            run(parser.parse_args().mode,Path(d))
    except (OSError,ValueError,subprocess.CalledProcessError) as e: sys.exit(str(e))
