#!/usr/bin/env bash
# Limit legacy resources without removing native UI fonts or terminal support.
set -eu
[[ "${2:-}" == --first-call ]] || exit 0
root="${1:?Missing ramdisk directory}"
[[ -d "$root/system" && -d "$root/twres" ]] || exit 1
# LVGL has its own fonts. Retain Roboto for legacy compatibility dialogs.
find "$root/twres/fonts" -maxdepth 1 -type f -name '*.ttf' ! -name Roboto-Regular.ttf -delete
# Retain the xterm family used by the built-in terminal.
if [[ -d "$root/system/etc/terminfo" ]]; then
    find "$root/system/etc/terminfo" -type f ! -name 'xterm*' -delete
    find "$root/system/etc/terminfo" -type l ! -name 'xterm*' -delete
fi
# Stock fingerprint enrollment TAs are not used by this recovery's credential
# decryption, which uses the Beanpod KeyMint and Gatekeeper services.
rm -f "$root/vendor/thh/ta/511ead0a000000000000000000000000.ta" \
    "$root/vendor/thh/ta/7778c03fc30c4dd0a319ea29643d4d4b.ta" \
    "$root/vendor/thh/ta/8888c03fc30c4dd0a319ea29643d4d4b.ta"
chmod 0755 "$root/vendor/bin/wmt_loader" "$root/vendor/bin/wmt_launcher"
echo 'dew: trimmed legacy resources and unused fingerprint TAs'
