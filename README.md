# AERA Recovery 16.0 for Xiaomi dew

Device tree for Redmi 15C 4G / POCO C85 4G (`dew`, MT6768), based on
[Ditzzy's OrangeFox tree](https://github.com/OhMyDitzzy/device_tree_xiaomi_dew_ofox).

## Pre-WLAN branch

`aera-16.0-prewifi` targets the native 720×1600 UI and compiles `kmoell` into
AERA. `aera-16.0` keeps the experimental WLAN implementation. Use a fresh
product output when switching branches; the compiler cache can be reused.

The manually patched **prewifi v1** image booted recovery and HyperOS
OS4.0.8.0.XBNMIXM on dew. Its SHA-256 is
`9383d0735ea8e784e5c86c8cbab45771c661669a3bc8b105da2870410a9386b0`.
It used an older recovery executable: touch and decryption worked, startup
and decryption were slow, and About did not show the maintainer. The source
build below is a new candidate and needs its own device test.

## Build on Linux

From your AERA source directory:

```bash
repo init -u https://github.com/AERA-Recovery/android_manifest.git -b aera-16.0
repo sync -c --force-sync --no-clone-bundle --no-tags -j"$(nproc)"
git clone -b aera-16.0-prewifi https://github.com/kmoell/android_device_xiaomi_dew-AERA.git device/xiaomi/dew
export AERA_BUILD_DEVICE=dew
source build/envsetup.sh
lunch twrp_dew-bp2a-eng
mka adbd vendorbootimage
```

The build output `out/target/product/dew/vendor_boot.img` is a gzip intermediate.
Install `python3-lz4` and package it with `vendor_boot.img` extracted from the
**OS4.0.8.0.XBNMIXM** fastboot ROM:

```bash
python3 device/xiaomi/dew/pack-vendor-boot.py \
  --stock /path/to/stock/vendor_boot.img \
  --intermediate out/target/product/dew/vendor_boot.img \
  --avbtool external/avb/avbtool.py \
  --output "out/vendor_boot-$(git -C device/xiaomi/dew rev-parse --short HEAD).img"
```

The packager keeps stock PLATFORM, DTB and bootconfig, and swaps in AERA's
recovery ramdisk in legacy LZ4. The installed `boot.img` supplies the stock
kernel. GitHub Actions can package the image if given an HTTPS URL for the same
stock `vendor_boot.img`; otherwise it uploads the gzip intermediate for local
packaging.

The packager checks for the compiled maintainer, the 23 recovery modules
for 6.6.118 and stale WLAN files. Separately from the 64 MiB partition limit,
it requires 2 MiB of headroom before the DTB address after page-aligning
PLATFORM, RECOVERY and the stock `init_boot` ramdisk (2,790,398 bytes).
This is a conservative packaging rule, not a diagnosis of the prior boot loop.
It assumes the stock generic ramdisk size; check it again for modified init_boot.

## GitHub Actions logs

Run **Build AERA for dew** on `aera-16.0-prewifi`. Under **Artifacts** on the run
page, `aera-dew-logs-<attempt>` contains the complete build step output, runner
resource samples, and any available Soong/Ninja diagnostics. GitHub keeps it
for 14 days. If the runner disconnects before the final upload, look for
`aera-dew-logs-pre-build-<attempt>` (setup and sync) and the live build step log.
