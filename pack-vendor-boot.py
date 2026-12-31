#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Replace the OS4.0.8.0.XBNMIXM vendor_boot RECOVERY fragment with AERA."""

import argparse
import gzip
import hashlib
import os
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

PARTITION_SIZE = 64 * 1024 * 1024
STOCK_SHA256 = 'de90956342aca4d00d194d8aa756a87210a22feaa595fdf679679b99700274b4'
# Compressed generic ramdisk length at offset 12 of stock OS4.0.8.0.XBNMIXM
# init_boot.img (SHA-256 2435a77e05cc322988af3c6f629ef62a943eeec1be3a9138831354c7911cec3e).
STOCK_INIT_RAMDISK = 2790398
MIN_DTB_MARGIN = 2 * 1024 * 1024
LZ4_MAGIC = b'\x02\x21\x4c\x18'
LZ4_BLOCK = 8 * 1024 * 1024
FSTAB = 'first_stage_ramdisk/fstab.mt6768'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unpack(image):
    require(len(image) >= 4096 and image[:8] == b'VNDRBOOT', 'Not a vendor_boot image')
    version, page = struct.unpack_from('<2I', image, 8)
    ramdisk_size, = struct.unpack_from('<I', image, 24)
    header_size, dtb_size = struct.unpack_from('<2I', image, 2096)
    table_size, count, entry_size, config_size = struct.unpack_from('<4I', image, 2112)
    require((version, page, header_size, count, entry_size) == (4, 4096, 2128, 2, 108)
            and table_size == count * entry_size, 'Unexpected v4 dew header/table layout')
    dtb_at = page + align(ramdisk_size)
    table_at = dtb_at + align(dtb_size)
    config_at = table_at + align(table_size)
    require(config_at + config_size <= len(image), 'Truncated vendor_boot image')
    fragments = []
    cursor = 0
    for i, expected in enumerate(((1, b''), (2, b'recovery'))):
        start = table_at + i * entry_size
        entry = image[start:start + entry_size]
        size, offset, kind = struct.unpack_from('<3I', entry)
        name = entry[12:44].split(b'\0', 1)[0]
        require((kind, name) == expected and offset == cursor and size > 0,
                'Unexpected ramdisk fragment order or type')
        cursor += size
        require(cursor <= ramdisk_size, 'Truncated ramdisk fragment')
        fragments.append((entry, image[page + offset:page + cursor]))
    require(cursor == ramdisk_size, 'Unexpected bytes outside ramdisk fragments')
    return (image[:page], image[dtb_at:table_at], fragments,
            image[table_at:config_at], image[config_at:config_at + align(config_size)])


def align(size):
    return (size + 4095) & ~4095


def check_dtb_margin(header, platform_size, recovery_size):
    """Conservative load budget, independent of the flash partition limit."""
    ramdisk_addr, = struct.unpack_from('<I', header, 20)
    dtb_addr, = struct.unpack_from('<Q', header, 2104)
    used = sum(align(n) for n in (platform_size, recovery_size, STOCK_INIT_RAMDISK))
    margin = dtb_addr - ramdisk_addr - used
    require(margin >= MIN_DTB_MARGIN,
            f'DTB margin {margin} bytes below required {MIN_DTB_MARGIN} bytes '
            f'(page-aligned ramdisks including stock init_boot: {used} bytes)')
    return margin


def check_prewifi(files):
    require({'system/bin/recovery', 'init.recovery.mt6768.rc'} <= files.keys(),
            'Missing recovery binary or device init file')
    binary = files['system/bin/recovery'][1]
    require(b'kmoell\0' in binary, 'Expected compiled AERA maintainer kmoell')
    require(b'sys.aera.wlan.up' not in binary and
            b'init.recovery.wifi.rc' not in files['init.recovery.mt6768.rc'][1],
            'Unexpected WLAN support in pre-WLAN build')
    forbidden = {'init.recovery.wifi.rc', 'system/bin/init.recovery.wlan-iface.sh',
                 'vendor/bin/wmt_loader', 'vendor/bin/wmt_launcher', 'system/bin/wpa_supplicant',
                 'vendor/lib/modules/wlan_drv_gen4m_6768.ko', 'vendor/lib/modules/wmt_drv.ko'}
    stale = sorted(forbidden.intersection(files))
    require(not stale, f'Unexpected WLAN files; use a clean product output: {stale}')
    modules = [n for n in files if n.endswith('.ko')]
    require(len(modules) == 23, f'Expected 23 recovery modules, found {len(modules)}')
    for name in modules:
        require(b'vermagic=6.6.118-android15-8-' in files[name][1], f'Wrong module: {name}')


def legacy_lz4(data):
    import lz4.block

    result = bytearray(LZ4_MAGIC)
    for offset in range(0, len(data), LZ4_BLOCK):
        block = lz4.block.compress(data[offset:offset + LZ4_BLOCK],
                                   mode='high_compression', compression=12, store_size=False)
        result.extend(struct.pack('<I', len(block)))
        result.extend(block)
    return bytes(result)


def unlegacy_lz4(data):
    import lz4.block

    require(data.startswith(LZ4_MAGIC), 'Expected legacy LZ4 ramdisk')
    raw = bytearray()
    pos = len(LZ4_MAGIC)
    while pos < len(data):
        require(len(data) - pos >= 4, 'Truncated legacy LZ4 block header')
        size, = struct.unpack_from('<I', data, pos)
        pos += 4
        require(0 < size <= len(data) - pos, 'Invalid legacy LZ4 block size')
        raw.extend(lz4.block.decompress(data[pos:pos + size], uncompressed_size=LZ4_BLOCK))
        pos += size
    return raw


def ramdisk_files(raw):
    """Read newc members, retaining the mode and ownership for overlap checks."""
    pos = 0
    files = {}
    while pos < len(raw):
        require(raw[pos:pos + 6] == b'070701', 'Invalid ramdisk newc header')
        fields = tuple(int(raw[i:i + 8], 16) for i in range(pos + 6, pos + 110, 8))
        size, name_size = fields[6], fields[11]
        name_end = pos + 110 + name_size
        start = (name_end + 3) & ~3
        require(name_size > 1 and raw[name_end - 1:name_end] == b'\0'
                and start + size <= len(raw), 'Truncated ramdisk member')
        name = raw[pos + 110:name_end - 1].decode()
        if name == 'TRAILER!!!':
            require(not any(raw[start:]), 'Unexpected data after recovery CPIO trailer')
            return files
        require(name not in files, f'Duplicate ramdisk member: {name}')
        files[name] = (fields[1:4], raw[start:start + size])
        pos = (start + size + 3) & ~3
    raise ValueError('Missing ramdisk newc trailer')


def data_rows(data):
    rows = []
    for line in data.splitlines():
        fields = line.split(b'#', 1)[0].split()
        if len(fields) >= 2 and fields[1] in (b'/data', b'/metadata'):
            rows.append(tuple(fields))
    require(len(rows) == 2 and rows[0][1] != rows[1][1], 'Expected one /data and /metadata row each')
    return sorted(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check-intermediate', action='store_true',
                        help='Only check the pre-WLAN build profile; does not verify final size')
    parser.add_argument('--stock', type=Path)
    parser.add_argument('--intermediate', type=Path, required=True)
    parser.add_argument('--avbtool', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.check_intermediate:
        if args.stock or args.avbtool or args.output:
            parser.error('--check-intermediate only takes --intermediate')
        fragments = unpack(args.intermediate.read_bytes())[2]
        check_prewifi(ramdisk_files(gzip.decompress(fragments[1][1])))
        print('Pre-WLAN intermediate: compiled kmoell string and 23 OS4 modules checked')
        return
    if not (args.stock and args.avbtool and args.output):
        parser.error('packaging requires --stock, --avbtool and --output')
    require(args.output.resolve() not in (args.stock.resolve(), args.intermediate.resolve()),
            'Output must be distinct from both inputs')

    stock = args.stock.read_bytes()
    require(len(stock) == PARTITION_SIZE and hashlib.sha256(stock).hexdigest() == STOCK_SHA256,
            'Unexpected stock vendor_boot; use the exact OS4.0.8.0.XBNMIXM image')
    header, dtb, fragments, table, config = unpack(stock)
    platform = fragments[0][1]
    _, _, build_fragments, _, _ = unpack(args.intermediate.read_bytes())
    raw = gzip.decompress(build_fragments[1][1])
    installed = ramdisk_files(unlegacy_lz4(platform))
    recovery_files = ramdisk_files(raw)
    require({'init', 'system/bin/recovery', 'init.recovery.mt6768.rc', FSTAB,
             'system/etc/recovery.fstab'} <= recovery_files.keys(), 'Missing dew recovery files')
    for name in installed.keys() & recovery_files.keys():
        require(installed[name] == recovery_files[name], f'Recovery shadows stock PLATFORM: {name}')
    require(data_rows(recovery_files['system/etc/recovery.fstab'][1]) == data_rows(installed[FSTAB][1]),
            'Recovery /data and /metadata must match the stock first-stage fstab')
    check_prewifi(recovery_files)

    recovery = legacy_lz4(raw)
    margin = check_dtb_margin(header, len(platform), len(recovery))
    print(f'Page-aligned margin before DTB with stock init_boot: {margin} bytes')
    require(unlegacy_lz4(recovery) == raw, 'Legacy LZ4 round trip failed')
    prefix = bytearray(header)
    struct.pack_into('<I', prefix, 24, len(platform) + len(recovery))
    new_table = bytearray(table)
    struct.pack_into('<II', new_table, len(fragments[0][0]), len(recovery), len(platform))
    padding = bytes(align(len(platform) + len(recovery)) - len(platform) - len(recovery))
    avb = [sys.executable, str(args.avbtool)]
    footer_options = ['--partition_size', str(PARTITION_SIZE), '--partition_name', 'vendor_boot',
                      '--algorithm', 'NONE', '--hash_algorithm', 'sha256']
    limit = int(subprocess.check_output(avb + ['add_hash_footer', '--calc_max_image_size',
                                               *footer_options], text=True).strip())
    size = sum(map(len, (prefix, platform, recovery, padding, dtb, new_table, config)))
    require(size <= limit, f'vendor_boot payload {size} exceeds AVB payload limit {limit}')

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='dew-vendor-boot-', dir=args.output.parent) as work:
        image = Path(work) / 'vendor_boot.img'
        with image.open('wb') as stream:
            for data in (prefix, platform, recovery, padding, dtb, new_table, config):
                stream.write(data)
        subprocess.run(avb + ['add_hash_footer', '--image', str(image), *footer_options,
                              '--salt', os.urandom(32).hex()], check=True)
        subprocess.run(avb + ['verify_image', '--image', str(image)], check=True)
        final = image.read_bytes()
        require(len(final) == PARTITION_SIZE, 'Unexpected final partition size')
        require(unpack(final) == (prefix, dtb, [fragments[0], (new_table[108:216], recovery)],
                                  new_table, config), 'Packaged vendor_boot failed fragment verification')
        digest = hashlib.sha256(final).hexdigest()
        os.replace(image, args.output)
    print(f'{args.output}: {size} bytes + AVB/padding; SHA-256 {digest}')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, struct.error, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
