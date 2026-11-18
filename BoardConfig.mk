#
# SPDX-FileCopyrightText: The LineageOS Project
# SPDX-License-Identifier: Apache-2.0
#

DEVICE_PATH := device/xiaomi/veux

# Include the common OEM chipset BoardConfig.
include device/xiaomi/sm6375-common/BoardConfigCommon.mk

# DTB
TARGET_MERGE_DTBS_WILDCARD := blair
TARGET_MERGE_DTBOS_WILDCARD := veux*

# SEPolicy
BOARD_VENDOR_SEPOLICY_DIRS += $(DEVICE_PATH)/sepolicy/vendor

# Include the proprietary files BoardConfig.
include vendor/xiaomi/veux/BoardConfigVendor.mk
