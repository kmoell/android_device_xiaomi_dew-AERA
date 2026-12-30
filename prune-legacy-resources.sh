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
echo 'dew: retained native UI fonts and xterm terminal descriptions'
