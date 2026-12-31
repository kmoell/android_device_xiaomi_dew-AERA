# Copyright (C) 2026 Ditzzy
# SPDX-License-Identifier: Apache-2.0

# Avoid supersampling a 1440px canvas on dew's 720x1600 panel.
AERA_UI_ADAPTIVE_RESOLUTION := false
AERA_MAINTAINER := kmoell
# Pre-WLAN baseline: leave both AERA_ENABLE_WLAN and OF_ENABLE_WLAN unset.
# The final stock-format image is assembled after the gzip intermediate builds.
AERA_USE_LZ4_COMPRESSION := 0
AERA_FLASHLIGHT_ENABLE := 1
AERA_FL_PATH1 := /dev/dew-flashlight
AERA_VENDOR_BOOT_RECOVERY := 1
AERA_VIRTUAL_AB_DEVICE := 1
