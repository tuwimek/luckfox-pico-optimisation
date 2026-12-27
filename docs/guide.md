# Mac and Pico walkthrough

[Overview](../README.md) · [Measurements](../RESULTS.md) · [Recovery](../RECOVERY.md)

## Setup

Run each block on the machine indicated. Use one connected ADB device. You need Python 3 on the Mac and a USB data cable. The board does not need a compiler.

**Mac, from the extracted repository root.** This puts copies of the scripts in the same location used by the PDF. If those names already exist, check which version you are keeping.

~~~sh
mkdir -p ~/Downloads/Pico_Tools
cp -i flash_pico.sh luckfox_cma_v2.py ~/Downloads/Pico_Tools/
python3 --version
~~~

If `~/platform-tools/adb` is absent, install [Google Platform-Tools for Mac](https://developer.android.com/tools/releases/platform-tools) in your home directory.

~~~sh
(
  set -e
  cd "$HOME"
  url=https://dl.google.com/android/repository
  curl -fLO "$url/platform-tools-latest-darwin.zip"
  unzip platform-tools-latest-darwin.zip
)
~/platform-tools/adb version
~~~

Use a fresh working directory on the Mac containing the extracted `Luckfox_Pico_MicroSD_250607` image. Adjust the path below to suit your download. Already booted? Skip to [Baseline](#baseline). Keep the original `env.img` available for comparison.

## Fresh card

**Mac. Optional and destructive.** Get the original Pico microSD Buildroot firmware from [Luckfox](https://wiki.luckfox.com/Luckfox-Pico/Luckfox-Pico-RV1103/). Check every file against the table before proceeding. The supplied writer targets this exact seven-image layout. It does not write `update.img`.

~~~sh
cd ~/Downloads/Luckfox_Pico_MicroSD_250607
ls -lh
cat sd_update.txt
strings env.img
shasum -a 256 env.img
diskutil list external physical
~~~

| File | First sector (512 bytes) | Image bytes |
|---|---:|---:|
| env.img | 0 | 32,768 |
| idblock.img | 64 | 188,416 |
| uboot.img | 1,088 | 262,144 |
| boot.img | 2,112 | 3,224,064 |
| oem.img | 67,648 | 49,868,800 |
| userdata.img | 1,116,224 | 9,999,360 |
| rootfs.img | 1,640,512 | 161,153,024 |

The card layout needs 7,282,393,088 bytes. Back up the card. Disconnect unrelated external drives. Compare disk lists before and after insertion. Replace `diskN` with the current **whole external disk**, never a partition. The script checks the stock environment hash and file sizes. It cannot authenticate the firmware or tell whether you picked the intended drive.

~~~sh
bash ~/Downloads/Pico_Tools/flash_pico.sh diskN
~~~

Confirm the disk shown before entering the requested erase phrase. Wait for all seven comparisons and successful ejection. The 512-byte writes can take tens of minutes. Ctrl+T requests progress from dd. If macOS offers to initialise the card, choose Ignore. Insert the verified card with the Pico powered off, then connect USB.

## Baseline

**Mac.** Allow the board to boot and check for one device in the `device` state.

~~~sh
~/platform-tools/adb devices
~/platform-tools/adb shell
~~~

**Pico.** This firmware opened a root shell directly. The USB port gives privileged access. Restrict physical access and review network listeners before deployment.

~~~sh
id
uname -a
cat /etc/os-release
free -m
uptime
grep -i cma /proc/meminfo
cat /proc/cmdline
cat /proc/loadavg
top -b -n 1
lsmod
ls -l /dev/block/by-name/
~~~

Record readings after a few minutes at idle. [Compare with the test board](../RESULTS.md).

## Rockit

**Pico.** Optional for a headless installation. This step affects the multimedia stack. If you rely on it, keep a known-good spare and test your own workload. Avoid unloading Rockit live. First inspect the scripts.

~~~sh
cat /etc/init.d/S21appinit
cat /oem/usr/ko/insmod_ko.sh
~~~

The following block preserves the first backup, changes one startup line and checks shell syntax. If it stops before the final message, inspect the files and see [recovery](../RECOVERY.md).

~~~sh
(
  set -e
  cd /oem/usr/ko
  f=insmod_ko.sh
  test ! -e "$f.original"
  grep '^__insmod rockit[.]ko ' "$f"
  cp -p "$f" "$f.original"
  sed -i 's/^__insmod rockit[.]ko /# __insmod rockit.ko /' "$f"
  grep '^# __insmod rockit[.]ko ' "$f"
  sh -n "$f"
  sync
  echo "Rockit change checked"
)
~~~

Once checked, run `reboot` on the Pico. Reconnect from the Mac with `~/platform-tools/adb shell`. Repeat the baseline. The test board showed no rockit entry and retained rknpu. Linux still reported 33 MiB.

## Memory

**Pico.** Check the environment mapping and size first.

~~~sh
readlink /dev/block/by-name/env
cat /sys/class/block/mmcblk1p1/size
grep -o 'rk_dma_heap_cma=[^ ]*' /proc/cmdline
~~~

Proceed only with `/dev/mmcblk1p1`, `64` sectors and `rk_dma_heap_cma=24M`. Copy out 32 KiB and return to the Mac.

~~~sh
dd if=/dev/mmcblk1p1 of=/tmp/env_backup.img bs=512 count=64
exit
~~~

**Mac, in the extracted firmware directory.** Keep your backup outside the public Git repository. The following block stops if a backup already exists.

~~~sh
(
  set -e
  test ! -e env_backup.img
  ~/platform-tools/adb pull /tmp/env_backup.img ./env_backup.img
  cmp env.img env_backup.img
  shasum -a 256 env.img env_backup.img
  hexdump -C env_backup.img | head -20
)
~~~

Both originals must have this SHA-256 digest.

~~~text
77971aac65106491d7f33bd413464701a16b11615897d79bea35bf6b7b3224f9
~~~

The first four bytes store a little-endian CRC32 of the remaining 32,764 bytes. The utility changes the boot argument, pads the payload to its original length, calculates the new CRC and checks the resulting SHA-256. It uses ADB push and pull because exec-out closed on the tested board.

~~~sh
tool="$HOME/Downloads/Pico_Tools/luckfox_cma_v2.py"
python3 "$tool"
python3 "$tool" probe
~~~

Expect `Live partition verified: 24M` and `ADB transfers verified. No partition written.` Keep the device powered and connected. The following command **writes the boot environment**.

~~~sh
python3 "$tool" apply
~~~

Wait for `Read-back verified. Ready to reboot. CMA setting: 8M`. If verification fails, keep power connected and follow [recovery](../RECOVERY.md).

~~~sh
~/platform-tools/adb shell reboot
~~~

After USB reconnects, run on the Mac.

~~~sh
~/platform-tools/adb shell cat /proc/cmdline
~/platform-tools/adb shell grep -i cma /proc/meminfo
~/platform-tools/adb shell free -m
~/platform-tools/adb shell uptime
~~~

Look for `rk_dma_heap_cma=8M`, `CmaTotal: 8192 kB` and about 49 MiB total. Measure again after a few minutes and run your actual application. To undo either change, use [the recovery guide](../RECOVERY.md).
