#!/usr/bin/env -S PYTHONPATH=../../../tools/extract-utils python3
#
# SPDX-FileCopyrightText: The LineageOS Project
# SPDX-License-Identifier: Apache-2.0
#

import re

from os import path
from runpy import run_path

from extract_utils.main import (
    ExtractUtils,
    ExtractUtilsModule,
)
from extract_utils.fixups_lib import (
    lib_fixups,
    lib_fixups_user_type,
)
from extract_utils.file import File
from extract_utils.fixups_blob import (
    BlobFixupCtx,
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

def blob_fixup_cap_camcorder_profiles(
    ctx: BlobFixupCtx,
    file: File,
    file_path: str,
    caps: dict[int, tuple[int, int]],
    *args,
    **kwargs,
):
    # Drop profiles above what each camera streams, clamp the 1080p/high ones
    def cap_block(block: str, w: int, h: int) -> str:
        def cap_profile(m: re.Match) -> str:
            p = m.group(0)
            if int(re.search(r'width="(\d+)"', p).group(1)) <= w:
                return p
            if re.match(r'\s*<EncoderProfile quality="\w*(high|1080p)"', p):
                p = re.sub(r'width="\d+"', f'width="{w}"', p)
                return re.sub(r'height="\d+"', f'height="{h}"', p)
            return ''

        return re.sub(
            r'\s*<EncoderProfile .*?</EncoderProfile>', cap_profile, block, flags=re.S
        )

    with open(file_path, 'r', encoding='utf-8') as f:
        data = f.read()
    for cam, (w, h) in caps.items():
        data = re.sub(
            rf'<CamcorderProfiles cameraId="{cam}">.*?</CamcorderProfiles>',
            lambda m: cap_block(m.group(0), w, h),
            data,
            flags=re.S,
        )
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(data)


panel_convert = run_path(path.join(path.dirname(path.abspath(__file__)), 'panel-convert.py'))


def blob_fixup_qdcm_calib(ctx: BlobFixupCtx, file: File, file_path: str, *args, **kwargs):
    panel_convert['convert_file'](file_path, file_path)


blob_fixups: blob_fixups_user_type = {
    (
        'vendor/lib64/hw/fingerprint.goodix.default.so',
        'vendor/lib64/hw/fingerprint.silead.default.so',
        'vendor/lib64/sensors.elliptic.so',
    ): blob_fixup()
        .fix_soname(),
    # The Snapdragon color manager only reads JSON V3 panel calibrations
    'vendor/etc/display/qdcm_calib_data_xiaomi_k6s_38_0c_0a_fhd_dsc_video_dsi_panel.json': blob_fixup()
        .call(blob_fixup_qdcm_calib, need_tmp_dir=False),
    (
        'vendor/lib64/libalLDC.so',
        'vendor/lib64/libalhLDC.so',
    ): blob_fixup()
        .clear_symbol_version('AHardwareBuffer_allocate')
        .clear_symbol_version('AHardwareBuffer_describe')
        .clear_symbol_version('AHardwareBuffer_lock')
        .clear_symbol_version('AHardwareBuffer_release')
        .clear_symbol_version('AHardwareBuffer_unlock'),
    # Take the vendor enhanced framework path to expose the auxiliary cameras
    'vendor/lib64/hw/com.qti.chi.override.so': blob_fixup()
        .sig_replace('5c 15 04 94 20 0a 00 34', '20008052200a0034'),
    'vendor/etc/camera/camxoverridesettings.txt': blob_fixup()
        .regex_replace(r'logInfoMask=0x[0-9a-fA-F]+', 'logInfoMask=0x0'),
    # Macro streams up to 1440x1080, ultra wide up to 1080p
    'vendor/etc/media_profiles_vendor.xml': blob_fixup()
        .call(blob_fixup_cap_camcorder_profiles, {2: (1440, 1080), 3: (1920, 1080)}, need_tmp_dir=False),
    # Size the undistort NV12 OpenCL buffers as rows * cols, the 1.5 factor is already in rows
    'vendor/lib64/libwa_widelens_undistort.so': blob_fixup()
        .sig_replace('01 10 6f 1e 00 08 61 1e 19 00 78 1e', '01106f1e1f2003d51900781e'),
    'vendor/lib64/camera/components/com.qti.node.mialgocontrol.so': blob_fixup()
        .add_needed('libpiex_shim.so'),
    # Use 128x32 instead of the blair-only 512x512 NV21_ZSL layout (the GPU node assumes the implicit one)
    'vendor/lib64/libcamxexternalformatutils.so': blob_fixup()
        .sig_replace('df ed 07 71 80 e1 ff 54', 'dffd3f7180e1ff54')
        .sig_replace('bf ed 07 71 00 f3 ff 54', 'bffd3f7100f3ff54')
        .sig_replace('7f ed 07 71 60 ed ff 54', '7ffd3f7160edff54')
        .sig_replace('5f ed 07 71 80 fb ff 54', '5ffd3f7180fbff54')
        .sig_replace('5f ed 07 71 00 fb ff 54', '5ffd3f7100fbff54')
        .sig_replace('3f ed 07 71 60 fd ff 54', '3ffd3f7160fdff54')
        .sig_replace('13 01 00 00 40 00 00 00 40 00 00 00 00 10 00 00', '13010000800000002000000000100000'),
    # Use gralloc (MMM) NV12 alignment for internal node buffers instead of legacy msm_media_info 512
    'vendor/lib64/libcom.qti.chinodeutils.so': blob_fixup()
        .sig_replace('00 11 00 11 17 0f 0f 0f 0f 09 09 00 00 11 00 11 17 0f 0f 0f 0f 09 09 00', '11110011170f0f0f0f09090011110011170f0f0f0f090900')
        .sig_replace('00 02 00 00 20 00 00 00 00 02 00 00 20 00 00 00', '20000000200000000002000020000000')
        .sig_replace('00 01 00 00 10 00 00 00 00 01 00 00 20 00 00 00', '10000000100000000001000020000000')
        .sig_replace('8b fd 03 11 68 5d 18 12', '8b3d0011686d1c12')
        .sig_replace('30 03 08 31', '30830031')
        .sig_replace('69 5b 17 12', '696b1b12'),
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
