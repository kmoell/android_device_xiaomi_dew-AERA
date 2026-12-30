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

Artifact: `out/target/product/dew/vendor_boot.img`. The tree uses the stock
kernel from the installed boot image. This port has not been built or boot-tested.
