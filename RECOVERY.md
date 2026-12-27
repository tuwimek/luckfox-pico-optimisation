# Recovery

[Walkthrough](docs/guide.md) · [What was tested](RESULTS.md)

Keep the original `env_backup.img` and the working spare card. The two changes live in different partitions. Restoring one leaves the other untouched.

## A write failed or the session disconnected

Keep power connected. Do not reboot after an unconfirmed write. From the Mac, in the folder containing the original backup, check that exactly one Pico is connected.

~~~sh
~/platform-tools/adb devices
python3 ~/Downloads/Pico_Tools/luckfox_cma_v2.py probe
~~~

A successful probe identifies either the original 24M or the known 8M partition contents. These are the saved settings for the next boot. The running kernel retains its old settings until reboot. If the probe cannot recognise the bytes, stop and preserve the original backup. Do not bypass the digest check. Copy any important live data off the board while ADB still works.

## Restore 24M with working ADB

Use the Mac and the directory containing the verified stock backup. If the saved image is already 24M, the tool skips the write.

~~~sh
python3 ~/Downloads/Pico_Tools/luckfox_cma_v2.py restore
~~~

After a verified 24M read-back or confirmation that 24M is already saved, reboot separately.

~~~sh
~/platform-tools/adb shell reboot
~~~

Reconnect and check that `CmaTotal` reads 24576 kB and the boot argument ends in `24M`.

~~~sh
~/platform-tools/adb shell grep -i cma /proc/meminfo
~/platform-tools/adb shell cat /proc/cmdline
~~~

## Re-enable Rockit

Restore 24M first if you intend to resume multimedia work. Open a shell using `~/platform-tools/adb shell`. Run on the Pico only if the backup came from this firmware version.

~~~sh
(
  set -e
  cd /oem/usr/ko
  grep '^__insmod rockit[.]ko ' insmod_ko.sh.original
  sh -n insmod_ko.sh.original
  cp -p insmod_ko.sh.original insmod_ko.sh
  sync
  echo "Rockit startup restored"
)
~~~

Once the final message appears, run `reboot` on the board. After it reconnects, run `~/platform-tools/adb shell lsmod` from the Mac and look for rockit.

## No successful boot

Check the USB cable and reader first. If the card cannot boot, disconnect power and try the spare. Preserve the affected card for data recovery. Use the [fresh card instructions](docs/guide.md#fresh-card) on a separate card with the original firmware. Reflashing overwrites data.

The restore path was tested using simulated ADB transfers. The test Pico was left running with 8M and Rockit disabled.
