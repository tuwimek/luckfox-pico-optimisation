# What I measured

[Overview](README.md) · [Walkthrough](docs/guide.md) · [Recovery](RECOVERY.md)

## Board and system

- Original RV1103 Pico with 64 MiB RAM. The physical range was `00000000-03ffffff` in `/proc/iomem`.
- Buildroot 2023.02.6, Linux 5.10.160 #22, BusyBox 1.36.1. No swap.
- ADB root shell over USB. Board Python was 3.11.6. The environment editing tool ran on the Mac.
- Factory images were written to two 32 GB microSD cards. The optimisation run used a Kingston SDCA3/32GB.

## Memory

Selected fields from `free -m`, in rounded MiB.

| State | Total | Used | Free | Shared | Buff/cache | Available |
|---|---:|---:|---:|---:|---:|---:|
| Factory | 33 | 9 | 3 | 0 | 20 | 20 |
| Rockit skipped, CMA 24M | 33 | 9 | 5 | 0 | 19 | 21 |
| Rockit skipped, CMA 8M | 49 | 9 | 19 | 0 | 21 | 36 |

The kernel reported `CmaTotal` of 24,576 kB, 24,576 kB and 8,192 kB respectively. The final boot command line contained `rk_dma_heap_cma=8M`. Changing this reservation moved 16 MiB into Linux's reported total. The available column estimates headroom for applications and will vary over time.

## Why the high load?

A single stock `top -b -n 1` sample showed 83% idle and a one-minute load of 10.21. Ten threads had a state beginning with D.

~~~text
vlog   valloc   vsys   vrga_0   vrga_1
venc   rkisp-vir0   vpss   vrgn   vmcu
~~~

Linux counts tasks in uninterruptible sleep towards load. The stock one-minute figure was 10.12 shortly after 3m 31s uptime. With Rockit disabled it was 0.27 at 3m 22s. That supports the thread explanation. I did not capture a matched pair of thread stacks or measure application throughput.

## Verification boundary

| Check | Evidence |
|---|---|
| Original seven raw image writes and read-back | Performed on physical cards with 512-byte dd operations |
| Packaged Bash wrapper | Rehearsed against a simulated disk with macOS-specific commands mocked |
| Rockit startup edit | Rebooted and confirmed rockit absent. rknpu remained listed on the 24M boot |
| 8M environment | Probed, written, read back, rebooted and checked on the actual Pico |
| Restore mode | Simulated ADB only. The physical board was left at 8M |
| Camera, NPU and sustained workloads at 8M | Still untested |

## Sources and context

- [Luckfox board variants](https://wiki.luckfox.com/Luckfox-Pico/Luckfox-Pico-RV1103/)
- [Luckfox memory and storage notes](https://wiki.luckfox.com/Luckfox-Pico-RV1106/FAQ/Memory-Storage/)
- [Luckfox RKNN troubleshooting](https://wiki.luckfox.com/Luckfox-Pico-RV1106/FAQ/RKNN/)
- [Linux load averages](https://man7.org/linux/man-pages/man1/uptime.1.html)
- [Kernel documentation for /proc/meminfo](https://docs.kernel.org/filesystems/proc.html)
