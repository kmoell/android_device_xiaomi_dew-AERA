#!/usr/bin/env bash
set -eo pipefail

cd "$AERA_SRC"
mkdir -p device/xiaomi/dew
rsync -a --exclude=/.git/ --exclude=/.github/ "$GITHUB_WORKSPACE/" device/xiaomi/dew/
source build/envsetup.sh
lunch twrp_dew-bp2a-eng
if type mka >/dev/null 2>&1; then
    mka -j2 adbd vendorbootimage
else
    m -j2 adbd vendorbootimage
fi
test -s out/target/product/dew/vendor_boot.img
/usr/bin/python3 device/xiaomi/dew/pack-vendor-boot.py --check-intermediate \
    --intermediate out/target/product/dew/vendor_boot.img
