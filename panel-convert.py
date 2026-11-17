#!/usr/bin/env python3
#
# SPDX-FileCopyrightText: The LineageOS Project
# SPDX-License-Identifier: Apache-2.0
#
# Convert a legacy QDCM panel calibration XML (libsdm-color) into the JSON V3
# calibration read by the Snapdragon color (STC) manager.
#
#   panel-convert.py <in.xml> <out.json>
#   panel-convert.py --self-check <in.xml>
#

import json
import os
import struct
import sys
import xml.etree.ElementTree as ET

# XML FeatureType ids
PCC = 2
GAMUT = 3
GAMUT_COARSE = 4
IGC = 7
GC = 8
PA = 14
DITHER = 20
PA_DITHER = 22
DE = 23
HDR_BLOB = 28
GAME_BLOB = 29

# blair/holi DSPP has no 3D gamut LUT: the stock SDM skipped it, STC JSONs for blair omit it
DROPPED = (GAMUT, GAMUT_COARSE)

PRIMARIES = {'dcip3': 'P3', 'srgb': 'sRGB'}
PCC_KEYS = ('c', 'r', 'g', 'b', 'rg', 'gb', 'rb', 'rr', 'gg', 'bb', 'rgb')
# SDE LUT channel order is c0 = G, c1 = B, c2 = R
LUT_CHANNELS = ('G', 'B', 'R')
SLOPE = {'trapezoidEdgeLeft': 'SLOPE', 'trapezoidEdgeRight': 'SLOPE'}
COPYRIGHT = (
    '<!--Copyright(c) 2021 Qualcomm Technologies, Inc.All Rights Reserved. '
    'Qualcomm Technologies Proprietary and Confidential.-->'
)


def swap(data: bytes) -> bytes:
    # STC JSON values are byte-pair swapped, aligned to the end of the string
    out = bytearray(data)
    for i in range(len(out) % 2, len(out) - 1, 2):
        out[i], out[i + 1] = out[i + 1], out[i]
    return bytes(out)


def encode(obj) -> str:
    text = json.dumps(obj, sort_keys=True, separators=(',', ':'))
    return swap(text.encode()).hex().upper()


def decode(value: str):
    return json.loads(swap(bytes.fromhex(value)))


def words(data: bytes, fmt: str = 'I') -> tuple:
    return struct.unpack(f'<{len(data) // 4}{fmt}', data[: len(data) // 4 * 4])


def lut(data: bytes, entries: int) -> dict:
    # u32 flags, u32 length, u32 unused, then 3 channels of 1024 slots
    w = words(data)
    flags, length = w[0], w[1]
    assert length <= entries, length
    luts = {}
    for i, ch in enumerate(LUT_CHANNELS):
        luts[f'lut{ch}'] = list(w[3 + i * 1024 : 3 + i * 1024 + length])
    return flags, length, luts


def conv_igc(data: bytes, enable: bool) -> dict:
    flags, length, luts = lut(data, 256)
    for ch in luts.values():
        # shortcut: the XML has no c*_last entry, use full scale like the STC JSONs do
        ch.append(4095)
    return {
        'displayID': 0,
        'enable': enable,
        'ditherEnable': bool(flags & 0x10000),
        'ditherStrength': (flags >> 16) & 0xFE,
        **luts,
    }


def conv_gc(data: bytes, enable: bool) -> dict:
    _, length, luts = lut(data, 1024)
    assert length == 1024, length
    return {'bitsRounding': 10, 'displayID': 0, 'enable': enable, **luts}


def conv_pcc(data: bytes, enable: bool) -> dict:
    d = struct.unpack('<34d', data)
    pcc = {'disableBeforeUpload': False, 'displayID': 0, 'enable': enable}
    for i, ch in enumerate('RGB'):
        pcc[ch] = dict(zip(PCC_KEYS, d[1 + i * 11 : 12 + i * 11]))
    return pcc


def neutral_pa() -> dict:
    mem = {
        'blendingEnable': True,
        'displayID': 0,
        'enable': False,
        'protectContrast': True,
        'protectVsSixZone': True,
    }
    thr = {'max': 90, 'min': 10, 'offset': 30, **SLOPE}
    return {
        'MemColSkin': {**mem, **mem_ranges(0, 45)},
        'MemColSky': {**mem, **mem_ranges(195, 255)},
        'MemColFol': {**mem, **mem_ranges(75, 135)},
        'SixZone': {
            'displayID': 0,
            'enable': False,
            'hueCurve': [0] * 384,
            'satCurve': [0] * 384,
            'valCurve': [0] * 384,
        },
        'SixZoneThresholds': {'displayID': 0, 'sat': dict(thr), 'val': dict(thr)},
        'cont': 0.0,
        'hue': 0,
        'sat': 0.0,
        'satThresh': 0.0,
        'val': 0.0,
    }


def mem_ranges(hmin, hmax, hmid=15, smin=0, smax=100, smid=33, vmin=0, vmax=100, vmid=33):
    def comp(lo, hi, mid):
        return {'adj': 0, 'max': hi, 'mid': mid, 'min': lo, 'protect': True, **SLOPE}

    return {
        'hue': comp(hmin, hmax, hmid),
        'sat': comp(smin, smax, smid),
        'val': comp(vmin, vmax, vmid),
    }


def conv_pa(data: bytes, enable: bool) -> dict:
    pa = neutral_pa()
    if not enable:
        return pa
    w, f = words(data, 'i'), words(data, 'f')
    flags = w[0]
    pa.update(hue=w[1], sat=f[2], val=f[3], cont=f[4], satThresh=f[5])

    # memory colors: 21-word blocks, 5 adjustment words first; no k6s mode adjusts them,
    # refuse instead of silently dropping one
    for name, base in (('MemColSkin', 9), ('MemColSky', 30), ('MemColFol', 51)):
        assert not any(w[base : base + 5]), f'{name}: memory color adjustment not supported'
        b, r = w[base + 5 : base + 21], f[base + 5 : base + 21]
        pa[name].update(
            mem_ranges(b[7], b[6], b[0], int(r[10]), int(r[9]), b[1], int(r[13]), int(r[12]), b[2])
        )

    thr = pa['SixZoneThresholds']
    thr['sat'].update(max=w[73], min=w[74], offset=w[79])
    thr['val'].update(max=w[76], min=w[77], offset=w[80])

    length = w[85]
    assert length == 384, length
    curve = struct.unpack(f'<{length * 3}d', data[344 : 344 + length * 24])
    pa['SixZone'].update(
        enable=bool(flags & 0x100),
        hueCurve=[int(v) for v in curve[0::3]],
        satCurve=[int(v) for v in curve[1::3]],
        valCurve=[int(v) for v in curve[2::3]],
    )
    return pa


def conv_dither(data: bytes, enable: bool) -> dict:
    w = words(data)
    return {
        'displayID': 0,
        'enable': enable,
        'ditherMode': 'LUMA' if w[0] & 1 else 'INTERLEAVE',
        'strengthG': w[1],
        'strengthR': w[2],
        'strengthB': w[3],
        'temporalEnable': w[4],
        'matrix': list(w[6 : 6 + w[5]]),
    }


def conv_blob(data: bytes) -> str:
    return data.rstrip(b'\0').decode()


def convert_mode(mode: ET.Element) -> dict:
    gamut = mode.get('ColorGamut')
    intent = int(mode.get('RenderIntent'))
    if intent >= 0x100:
        # vendor render intents are passed through as Android render intents
        stc_intent, intent_name = intent, mode.get('PictureQuality')
    elif gamut in PRIMARIES:
        # Android COLORIMETRIC(0)... maps to STC kColorimetric(1)...
        stc_intent, intent_name = intent + 1, 'Standard'
    else:
        stc_intent, intent_name = 0, 'Standard'  # STC kNative

    out = {
        'Applicability': {
            'ColorPrimaries': PRIMARIES.get(gamut, 'sRGB'),
            'GammaTransfer': 'sRGB',
            'RenderIntent': stc_intent,
            'RenderIntentName': intent_name,
        },
        'DynamicRange': mode.get('DynamicRange', 'sdr').upper(),
        'WhitePoint': int(mode.get('WhitePoint', '0')) or 6500,
    }

    blocks = {
        'Dither': {'displayID': 0, 'enable': False},
        'GC': None,
        'IGC': None,
        'PCC': None,
        'Pa': neutral_pa(),
        'PaDither': {
            'displayID': 0,
            'enable': 0,
            'matrix': [0] * 16,
            'offsetEn': 0,
            'strength': 0,
        },
    }
    for feat in mode.iter('Feature'):
        ftype = int(feat.get('FeatureType'))
        enable = feat.get('Disable') != 'true'
        data = bytes.fromhex((feat.text or '').strip())
        assert len(data) == int(feat.get('DataSize')), ftype
        if ftype == PCC:
            blocks['PCC'] = conv_pcc(data, enable)
        elif ftype == IGC:
            blocks['IGC'] = conv_igc(data, enable)
        elif ftype == GC:
            blocks['GC'] = conv_gc(data, enable)
        elif ftype == PA:
            blocks['Pa'] = conv_pa(data, enable)
        elif ftype == DITHER:
            blocks['Dither'] = conv_dither(data, enable)
        elif ftype == HDR_BLOB and enable:
            blocks['HdrBlob'] = {'blob': conv_blob(data)}
        elif ftype == GAME_BLOB:
            blocks['GameBlob'] = {'blob': conv_blob(data), 'displayID': 0, 'enable': enable}
        elif ftype in DROPPED or (ftype in (PA_DITHER, DE) and not enable):
            continue
        else:
            raise ValueError(f'{mode.get("Name")}: unsupported feature {ftype}')

    for name in ('GC', 'IGC', 'PCC'):
        assert blocks[name] is not None, f'{mode.get("Name")}: no {name}'
    for name, block in blocks.items():
        out[f'PostBlend{name}'] = encode(block)
    return out


def convert(xml_text: str, panel: str) -> str:
    root = ET.fromstring(xml_text)
    modes = {m.get('Name'): convert_mode(m) for m in root.iter('Mode')}
    assert modes, 'no modes'
    return json.dumps({'Copyright': COPYRIGHT, panel: modes}, indent=4) + '\n'


def panel_name(path: str) -> str:
    name = os.path.splitext(os.path.basename(path))[0]
    return name.removeprefix('qdcm_calib_data_')


def convert_file(src: str, dst: str):
    with open(src, encoding='utf-8') as f:
        text = convert(f.read(), panel_name(dst))
    with open(dst, 'w', encoding='utf-8') as f:
        f.write(text)


def self_check(src: str):
    assert swap(swap(b'abcde')) == b'abcde' and decode(encode({'a': [1, 2.5]})) == {'a': [1, 2.5]}
    with open(src, encoding='utf-8') as f:
        xml_text = f.read()
    data = json.loads(convert(xml_text, 'panel'))['panel']
    assert len(data) == len(ET.fromstring(xml_text).findall('.//Mode'))

    seen = set()
    for name, mode in data.items():
        app = mode['Applicability']
        # HWC keys its color mode map by (primaries, intent, dynamic range)
        key = (app['ColorPrimaries'], app['RenderIntent'], mode['DynamicRange'])
        assert key not in seen, f'{name}: duplicate {key}'
        seen.add(key)
        blocks = {k[9:]: decode(v) for k, v in mode.items() if k.startswith('PostBlend')}
        for ch in 'RGB':
            igc, gc = blocks['IGC'][f'lut{ch}'], blocks['GC'][f'lut{ch}']
            assert len(igc) == 257 and max(igc) <= 4095, name
            assert len(gc) == 1024 and max(gc) <= 1023, name
        for curve in ('hueCurve', 'satCurve', 'valCurve'):
            assert len(blocks['Pa']['SixZone'][curve]) == 384, name
        print(f'{name}: {key} ' + ' '.join(k for k, v in blocks.items() if v.get('enable')))
    print('self-check OK')


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--self-check':
        self_check(sys.argv[2])
    elif len(sys.argv) == 3:
        convert_file(sys.argv[1], sys.argv[2])
    else:
        sys.exit(__doc__ or 'usage: panel-convert.py <in.xml> <out.json> | --self-check <in.xml>')
