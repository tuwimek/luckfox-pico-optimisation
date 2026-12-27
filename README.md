# Luckfox Pico RV1103 · Getting 16 MiB back on a 64 MiB board

I was setting up an £11 Luckfox Pico as a headless server for allotment sensors. The first surprise was that Linux reported only **33 MiB** of RAM. The second was a load average above 10 while the single CPU was 83% idle.

I changed one thing at a time. Skipping Rockit at startup brought the reported load down. Reducing the contiguous memory allocator (CMA) reservation from 24 to 8 MiB gave Linux another **16 MiB**, without a kernel rebuild or a full reflash.

![Linux reported 33 MiB with the original 24 MiB reservation and 49 MiB with an 8 MiB reservation.](docs/memory.svg)

| Snapshot | Linux total | Available | 1-minute load | Uptime |
|---|---:|---:|---:|---:|
| Stock | 33 MiB | 20 MiB | 8.51 | 1m 43s |
| Rockit disabled | 33 MiB | 21 MiB | 0.14 | 59s |
| Rockit disabled, CMA at 8 MiB | 49 MiB | 36 MiB | 0.05 | 38s |

These are boot snapshots at different uptimes. The 16 MiB change in reported total is the main result. The load figures do not measure CPU speed. [Raw readings and limitations](RESULTS.md)

## Will this work on my board?

I tested the original **Luckfox Pico RV1103**, 64 MiB, booting from microSD, using `Luckfox_Pico_MicroSD_250607`, Buildroot 2023.02.6 and Linux 5.10.160 #22 (armv7l). My host was an Apple M4 Mac. I used a USB data cable, ADB and Python 3.

**Check the image before writing.** This tool recognises one exact 32 KiB boot environment and its modified counterpart. Other firmware, variants, eMMC and SPI NAND layouts are outside this guide. A mismatched environment is a reason to stop. Keep the original backup and a bootable spare card.

This was a headless experiment. Skipping Rockit can break multimedia applications. A smaller CMA pool leaves less contiguous memory for hardware buffers. I have yet to test camera capture, video encoding or an actual RKNN model on this configuration.

## Start here

1. **Already booted?** Start with [the read-only baseline](docs/guide.md#baseline). For a blank card see [the Mac flashing instructions](docs/guide.md#fresh-card).
2. [Investigate the ten sleeping threads](docs/guide.md#rockit) and decide whether to skip Rockit. The RAM setting is separate. I tested 8 MiB with Rockit disabled.
3. [Back up the environment, probe, apply and verify](docs/guide.md#memory). The script never reboots the board.
4. Keep [recovery instructions](RECOVERY.md) handy. Restoring CMA and re-enabling Rockit are separate operations.

## What is included

| File | Purpose |
|---|---|
| [Mac and Pico walkthrough](docs/guide.md) | Commands labelled by machine, expected output and checkpoints |
| [Printable guide](docs/Luckfox_Pico_Reddit.pdf) | Nine pages with full source listings |
| [flash_pico.sh](flash_pico.sh) | Optional full-card writer for the stated image on macOS |
| [luckfox_cma_v2.py](luckfox_cma_v2.py) | Offline image check, USB transfer probe, apply and restore |
| [Offline tests](tests/test_cma.py) | Check hashes, simulated ADB transfers and failure handling |

The PDF refers to `Pico_Tools.zip`. The two scripts are already in this repository. Follow the [setup section](docs/guide.md#setup) to use the same paths. No firmware is bundled.

From the repository root, run the tests without a board or administrator privileges.

~~~sh
python3 -m unittest discover -s tests -v
bash -n flash_pico.sh
~~~

## Further testing

If you run an NPU workload, please share the exact board, kernel, model, input resolution, CMA setting, Rockit state and whether buffer allocation succeeded. A comparison with the same model at 24 MiB would be particularly useful.

## Credits and licence

Developed and tested on hardware by **Maciej Matwiejszyn**. **Sylog (ChatGPT)** assisted with engineering, code and documentation. [MIT licence](LICENSE) for the code and documentation in this repository.
