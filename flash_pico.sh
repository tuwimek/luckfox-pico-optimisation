#!/bin/bash
set -euo pipefail
disk=${1:-}
[[ "$disk" =~ ^disk[0-9]+$ ]] || exit 1
dev="/dev/$disk"
raw="/dev/r$disk"
external() {
  diskutil list external physical | grep "^$dev (external, physical):"
}
external
diskutil list "$dev"
size=$(diskutil info -plist "$dev" | plutil -extract TotalSize raw -)
[[ "$size" -ge 7282393088 ]] || exit 1
files=(env idblock uboot boot oem userdata rootfs)
starts=(0 64 1088 2112 67648 1116224 1640512)
bytes=(32768 188416 262144 3224064 49868800 9999360 161153024)
hash=77971aac65106491d7f33bd413464701a16b11615897d79bea35bf6b7b3224f9
[[ "$(shasum -a 256 env.img | awk '{print $1}')" == "$hash" ]] || exit 1
for i in "${!files[@]}"; do
  f="${files[i]}.img"
  [[ "$(stat -f %z "$f")" == "${bytes[i]}" ]] || exit 1
done
read -r -p "Type ERASE $disk to overwrite $dev: " answer
[[ "$answer" == "ERASE $disk" ]] || exit 1
sudo -v
external
diskutil unmountDisk "$dev"
for i in "${!files[@]}"; do
  f="${files[i]}.img"
  echo "Writing $f"
  sudo dd if="$f" of="$raw" bs=512 seek="${starts[i]}" conv=notrunc
done
sync
for i in "${!files[@]}"; do
  f="${files[i]}.img"
  n=$(( bytes[i] / 512 ))
  sudo dd if="$raw" bs=512 skip="${starts[i]}" count="$n" | cmp - "$f"
  echo "Verified $f"
done
diskutil eject "$dev"
echo "All seven images verified and card ejected."
