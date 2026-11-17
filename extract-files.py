#!/usr/bin/env -S PYTHONPATH=../../../tools/extract-utils python3
#
# SPDX-FileCopyrightText: The LineageOS Project
# SPDX-License-Identifier: Apache-2.0
#

from extract_utils.main import (
    ExtractUtils,
    ExtractUtilsModule,
)
from extract_utils.fixups_lib import (
    lib_fixups,
    lib_fixups_user_type,
)
from extract_utils.fixups_blob import (
    blob_fixup,
    blob_fixups_user_type,
)

namespace_imports = [
    'device/xiaomi/sm6375-common',
    'vendor/xiaomi/sm6375-common',
    'hardware/qcom-caf/wlan',
    'hardware/qcom-caf/blair',
    'hardware/xiaomi',
    'vendor/qcom/opensource/commonsys-intf/display',
]

lib_fixups: lib_fixups_user_type = {
    **lib_fixups,
}

blob_fixups: blob_fixups_user_type = {
    (
        'vendor/lib64/hw/fingerprint.goodix.default.so',
        'vendor/lib64/hw/fingerprint.silead.default.so',
        'vendor/lib64/sensors.elliptic.so',
    ): blob_fixup()
        .fix_soname(),
    'vendor/lib64/hw/fingerprint.fpc.default.so': blob_fixup()
        .fix_soname()
        .replace_needed('libion.so', 'libion_dmabufheap.so'),
    # Don't downmix VoIP RX to mono on a stereo PCM (pure AOSP path, stock runs vendor enhanced)
    'vendor/lib64/hw/audio.primary.holi.so': blob_fixup()
        .sig_replace('a8 b2 49 b9 f9 03 13 aa e8 e1 ff 34', 'a8b249b9f90313aa1f2003d5'),
    # Match the btaudio_offload_if CFI type ids (C codec_t vs C++ audio_format_t, int vs bool)
    'vendor/lib64/liba2dpoffload.so': blob_fixup()
        .sig_replace('20 26 8a d2 a0 29 a9 f2 c0 0d da f2 60 6f eb f2', 'a00897d28045a0f280f2c5f2e033e5f2')
        .sig_replace('20 26 8a d2 a0 29 a9 f2 c0 0d da f2 60 6f eb f2', 'a00897d28045a0f280f2c5f2e033e5f2')
        .sig_replace('a8 72 40 b9 1f 0d 00 71 60 05 00 54 a0 88 84 d2 80 24 a5 f2 c0 87 d4 f2 60 56 e0 f2', 'a87240b91f0d00716005005420f688d2a0e9aaf280cdd2f26083eef2'),
    'vendor/lib64/libvendor.goodix.hardware.biometrics.fingerprint@2.1.so': blob_fixup()
        .add_needed('libhidlbase_shim.so'),
    (
        'vendor/lib64/libwvhidl.so',
        'vendor/lib64/mediadrm/libwvdrmengine.so',
    ): blob_fixup()
        .add_needed('libcrypto_shim.so'),
    (
        'vendor/etc/init/init.veux.nfc.rc',
        'vendor/etc/libnfc-nxp.conf',
    ): blob_fixup()
        .regex_replace('/dev/pn553', '/dev/nq-nci'),
    (
        'vendor/lib64/libacdbloader.so',
        'vendor/lib64/libgf_ca.so',
        'vendor/lib64/libsl_fp_impl.so',
    ): blob_fixup()
        .replace_needed('libion.so', 'libion_dmabufheap.so'),
}  # fmt: skip

module = ExtractUtilsModule(
    'veux',
    'xiaomi',
    blob_fixups=blob_fixups,
    lib_fixups=lib_fixups,
    namespace_imports=namespace_imports,
    check_elf=True,
)

if __name__ == '__main__':
    utils = ExtractUtils.device(module)
    utils.run()
