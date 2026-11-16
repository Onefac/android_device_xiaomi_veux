/*
 * SPDX-FileCopyrightText: The LineageOS Project
 * SPDX-License-Identifier: Apache-2.0
 */

#include <hidl/LegacySupport.h>
#include <log/log.h>

#include "QtiAllocator.h"

using android::hardware::configureRpcThreadpool;
using android::hardware::joinRpcThreadpool;
using vendor::qti::hardware::display::allocator::V4_0::IQtiAllocator;
using vendor::qti::hardware::display::allocator::V4_0::implementation::QtiAllocator;

int main() {
    configureRpcThreadpool(4, true);

    android::sp<IQtiAllocator> service = new QtiAllocator();
    if (service->registerAsService() != android::OK) {
        ALOGE("Cannot register QTI Allocator 4 service");
        return 1;
    }

    joinRpcThreadpool();
    return 1;
}
