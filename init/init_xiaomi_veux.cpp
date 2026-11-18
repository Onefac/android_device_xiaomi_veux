/*
 * SPDX-FileCopyrightText: The LineageOS Project
 * SPDX-License-Identifier: Apache-2.0
 */

#include <libinit_xiaomi_sm6375.h>

static const variant_info veux_global_info = {
        .board_id = "S88006AA1",
        .brand = "Redmi",
        .device = "veux",
        .marketname = "Redmi Note 11 Pro 5G",
        .model = "2201116SG",
        .name = "veux_global",
        .build_fingerprint = "Redmi/veux_global/veux:13/TKQ1.221114.001/V816.0.12.0.TKCMIXM:user/release-keys",
};

static const variant_info veux_cn_info = {
        .board_id = "S88007AA1",
        .brand = "Redmi",
        .device = "veux",
        .marketname = "Redmi Note 11E Pro",
        .model = "2201116SC",
        .name = "veux",
        .build_fingerprint = "Redmi/veux/veux:13/TKQ1.221114.001/V14.0.5.0.TKCCNXM:user/release-keys",
};

static const variant_info peux_in_info = {
        .board_id = "S88007EA1",
        .brand = "Redmi",
        .device = "peux",
        .marketname = "Redmi Note 11 Pro+ 5G",
        .model = "2201116SI",
        .name = "peux_in",
        .build_fingerprint = "Redmi/peux_in/peux:13/TKQ1.221114.001/V816.0.12.0.TKCMIXM:user/release-keys",
};

static const variant_info veux_jp_info = {
        .board_id = "S88008BA1",
        .brand = "Redmi",
        .device = "veux",
        .marketname = "Redmi Note 11 Pro 5G",
        .model = "2201116SR",
        .name = "veux_jp",
        .build_fingerprint = "Redmi/veux_jp/veux:13/TKQ1.221114.001/V14.0.4.0.TKCJPXM:user/release-keys",
};

static const variant_info veux_p_global_info = {
        .board_id = "S88106BA1",
        .brand = "POCO",
        .device = "veux",
        .marketname = "POCO X4 Pro 5G",
        .model = "2201116PG",
        .name = "veux_p_global",
        .build_fingerprint = "POCO/veux_p_global/veux:13/TKQ1.221114.001/V816.0.12.0.TKCMIXM:user/release-keys",
};

static const variant_info peux_p_in_info = {
        .board_id = "S88107BA1",
        .brand = "POCO",
        .device = "peux",
        .marketname = "POCO X4 Pro 5G",
        .model = "2201116PI",
        .name = "peux_p_in",
        .build_fingerprint = "POCO/peux_p_in/peux:13/TKQ1.221114.001/V816.0.12.0.TKCMIXM:user/release-keys",
};

const std::vector<variant_info> variants = {
        veux_global_info,
        veux_cn_info,
        peux_in_info,
        veux_jp_info,
        veux_p_global_info,
        peux_p_in_info,
};
