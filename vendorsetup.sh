#!/bin/bash
# Copyright (C) 2026 Ditzzy
# SPDX-License-Identifier: Apache-2.0

if [[ "${AERA_BUILD_DEVICE:-${1:-}}" == dew ]]; then
    export AERA_BUILD_DEVICE=dew
    export AERA_TARGET_DEVICES=dew
    export AERA_BUILD_STATUS=Unofficial
    export AERA_VENDOR_BOOT_RECOVERY=1
    export AERA_VIRTUAL_AB_DEVICE=1
    export AERA_LOCAL_CALLBACK_SCRIPT=device/xiaomi/dew/prune-legacy-resources.sh
fi
