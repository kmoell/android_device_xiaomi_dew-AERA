# AERA Recovery 16.0 for Xiaomi dew

Device tree for Redmi 15C 4G / POCO C85 4G (`dew`, MT6768), based on
[Ditzzy's OrangeFox tree](https://github.com/OhMyDitzzy/device_tree_xiaomi_dew_ofox).

## Build on Linux

From your AERA source directory:

```bash
repo init -u https://github.com/AERA-Recovery/android_manifest.git -b aera-16.0
repo sync -c --force-sync --no-clone-bundle --no-tags -j"$(nproc)"
git clone -b aera-16.0 https://github.com/kmoell/android_device_xiaomi_dew-AERA.git device/xiaomi/dew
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
