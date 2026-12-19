// SPDX-License-Identifier: BSD-2-Clause-Patent
// Pure C/C++ decoder for Xiaomi Focus Pen (0x22:0x4d80, M80p) and Xiaomi Focus
// Pen Pro (0x22:0x5081, P81c; 14-byte Report 5 format referenced from
// Allenwdk/NativeFocusPenPro) BLE HID Report 5 pressure bytes and freshness
// bounds, shared between kernel intake and host tests.
#ifndef SHENG_PEN_BLE_PRESSURE_H
#define SHENG_PEN_BLE_PRESSURE_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define SHENG_PEN_PID_FOCUS_M80P 0x4d80u
#define SHENG_PEN_PID_FOCUS_PRO_P81C 0x5081u

static inline int sheng_pen_ble_decode_pressure(uint32_t report_id, const uint8_t *data,
                                                size_t size, uint32_t *out) {
    if (report_id != 5 || !data || !out) return 0;
    if (size >= 3 && data[0] == 5) {
        ++data;
        --size;
    } else if (size != 2) {
        return 0;
    }
    const uint32_t value = (uint32_t)data[0] | ((uint32_t)data[1] << 8);
    *out = value > 8191u ? 8191u : value;
    return 1;
}

static inline int sheng_pen_ble_decode_pressure_for_pid(uint32_t pid, uint32_t report_id,
                                                        const uint8_t *data, size_t size,
                                                        uint32_t *out) {
    if (pid == SHENG_PEN_PID_FOCUS_PRO_P81C) {
        if (report_id != 5 || !data || !out) return 0;
        if (size == 15 && data[0] == 5) {
            ++data;
            --size;
        } else if (size != 14) {
            return 0;
        }
        const uint32_t raw = (uint32_t)data[0] | ((uint32_t)data[1] << 8);
        if (!raw) {
            *out = 0;
            return 1;
        }
        if (raw >= 16383u) {
            *out = 8191u;
            return 1;
        }
        // Round up positive light touches so nonzero nib force never collapses to 0.
        uint32_t scaled = (raw * 8191u + 8191u) / 16383u;
        if (!scaled) scaled = 1u;
        *out = scaled > 8191u ? 8191u : scaled;
        return 1;
    }
    return sheng_pen_ble_decode_pressure(report_id, data, size, out);
}

static inline uint32_t sheng_pen_ble_fresh_pressure(uint32_t value, uint64_t timestamp,
                                                    uint64_t now, uint64_t max_age) {
    if (!timestamp || now < timestamp || now - timestamp >= max_age) return 0;
    return value > 8191u ? 8191u : value;
}

#ifdef __cplusplus
}
#endif

#endif
