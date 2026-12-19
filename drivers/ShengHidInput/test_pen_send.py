#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause-Patent
"""Host ASan/UBSan regression test for NativeHidInput pen lift-freeze, 120 Hz
button dispatch deduplication, and M80p/P81c Report 5 pressure decoding."""
import pathlib
import subprocess
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent
source = (ROOT / "NativeHidInput.cpp").read_text()

# Extract the production helper methods directly from NativeHidInput.cpp.
def extract_method(marker: str) -> str:
    start = source.index(marker)
    brace = source.index("{", start)
    depth = 1
    pos = brace + 1
    while depth:
        ch = source[pos]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
        pos += 1
    return source[start:pos]

pen_shortcut = extract_method("static bool penShortcutForMode(")
pen_button_action = extract_method("    static IOReturn penButtonAction(")
dispatch_buttons = extract_method("    void dispatchPenButtonsOnLoop(")
sync_buttons = extract_method("    static IOReturn penButtonsSyncAction(")
send_pen = extract_method("    bool sendPen(")

harness = f"""
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <vector>
#include "{ROOT / 'PenMotion.h'}"
#include "{ROOT / 'PenBlePressure.h'}"

using IOReturn = int;
constexpr IOReturn kIOReturnSuccess = 0;
constexpr IOReturn kIOReturnBadArgument = -1;
constexpr IOReturn kIOReturnNoMemory = -2;
constexpr int kIODirectionNone = 0;

struct OSObject {{}};
struct IOBufferMemoryDescriptor {{
    std::vector<unsigned char> data;
    static IOBufferMemoryDescriptor *withBytes(const void *bytes, size_t size, int) {{
        auto *buf = new IOBufferMemoryDescriptor;
        const auto *p = static_cast<const unsigned char *>(bytes);
        buf->data.assign(p, p + size);
        return buf;
    }}
}};
#define OSSafeReleaseNULL(ptr) do {{ delete (ptr); (ptr) = nullptr; }} while (0)

struct PenPointerSample {{ unsigned x, y; bool range, contact, scroll, rightBtn, middleBtn, keepPos; }};
struct PenShortcutPayload {{ uint8_t mods, key; }};

class NativeHidInput;
static NativeHidInput *keyboardDevice = nullptr;
static NativeHidInput *penPointerDevice = nullptr;
static unsigned penMotionOptions = PEN_MOTION_DEFAULT_V3;
static unsigned penKeymapOptions = PEN_MOTION_DEFAULT_V3;
static uint64_t gNowUs = 1000000;

static unsigned native_hid_pen_options(unsigned, bool) {{ return penMotionOptions; }}
static uint64_t penNowUs() {{ return gNowUs; }}

{pen_shortcut}

struct FakeWorkLoop {{
    using Action = IOReturn (*)(OSObject *, void *, void *, void *, void *);
    IOReturn runAction(Action fn, OSObject *owner, void *a0 = nullptr,
                       void *a1 = nullptr, void *a2 = nullptr, void *a3 = nullptr) {{
        return fn(owner, a0, a1, a2, a3);
    }}
}};

class NativeHidInput : public OSObject {{
public:
    FakeWorkLoop loop;
    FakeWorkLoop *inputLoop = &loop;
    uint8_t penButtonMask = 0;
    bool penPointerPositionValid = false;
    unsigned penPointerX = 0, penPointerY = 0;
    bool penScrollActive = false;
    penMotion::Scroll penScroll;
    penMotion::Filter penFilter;
    bool penDigitizerScroll = false;
    int penAnchorX = 0, penAnchorY = 0;
    bool penWasContact = false;
    int penLastContactX = 0, penLastContactY = 0;
    uint32_t penPrevButtons = 0;
    volatile uint32_t penPrevButtonsMirror = 0;
    bool penAuxRight = false, penAuxMiddle = false;

    std::vector<std::vector<unsigned char>> reports;
    std::vector<std::pair<uint8_t, uint8_t>> shortcuts;

    static unsigned transformCoordinate(int value, int maximum) {{
        if (value < 0) value = 0;
        if (value >= maximum) value = maximum - 1;
        return static_cast<unsigned>(static_cast<long long>(value) * 32767 / (maximum - 1));
    }}
    IOReturn submitReport(IOBufferMemoryDescriptor *buffer) {{
        reports.push_back(buffer->data);
        return kIOReturnSuccess;
    }}
    void sendShortcut(uint8_t mods, uint8_t key) {{
        shortcuts.push_back({{mods, key}});
    }}
    static IOReturn penAction(OSObject *owner, void *payload, void *, void *, void *) {{
        auto *self = static_cast<NativeHidInput *>(owner);
        auto *buf = IOBufferMemoryDescriptor::withBytes(payload, 10, kIODirectionNone);
        IOReturn r = self->submitReport(buf);
        OSSafeReleaseNULL(buf);
        return r;
    }}
{pen_button_action}
{dispatch_buttons}
{sync_buttons}
{send_pen}
}};

static unsigned u16le(const std::vector<unsigned char> &r, size_t off) {{
    return static_cast<unsigned>(r[off]) | (static_cast<unsigned>(r[off + 1]) << 8);
}}

int main() {{
    // 1. Pressure decoder: M80p (2-byte) + P81c (14-byte, 0..16383 -> 0..8191).
    {{
        uint32_t out = 999;
        uint8_t m80p[2] = {{0x34, 0x12}};
        assert(sheng_pen_ble_decode_pressure_for_pid(SHENG_PEN_PID_FOCUS_M80P, 5, m80p, 2, &out) && out == 0x1234);

        uint8_t p81cZero[14] = {{0}};
        assert(sheng_pen_ble_decode_pressure_for_pid(SHENG_PEN_PID_FOCUS_PRO_P81C, 5, p81cZero, 14, &out) && out == 0);

        uint8_t p81cLight[14] = {{1, 0}};
        assert(sheng_pen_ble_decode_pressure_for_pid(SHENG_PEN_PID_FOCUS_PRO_P81C, 5, p81cLight, 14, &out) && out == 1);

        uint8_t p81cMid[14] = {{0x00, 0x20}}; // 8192 / 16383 -> ~4096
        assert(sheng_pen_ble_decode_pressure_for_pid(SHENG_PEN_PID_FOCUS_PRO_P81C, 5, p81cMid, 14, &out));
        assert(out >= 4095 && out <= 4097);

        uint8_t p81cMax[14] = {{0xff, 0x3f}}; // 16383 -> 8191
        assert(sheng_pen_ble_decode_pressure_for_pid(SHENG_PEN_PID_FOCUS_PRO_P81C, 5, p81cMax, 14, &out) && out == 8191);

        uint8_t p81cPrefixed[15] = {{5, 0xff, 0x3f}};
        assert(sheng_pen_ble_decode_pressure_for_pid(SHENG_PEN_PID_FOCUS_PRO_P81C, 5, p81cPrefixed, 15, &out) && out == 8191);

        // Wrong lengths rejected.
        assert(!sheng_pen_ble_decode_pressure_for_pid(SHENG_PEN_PID_FOCUS_PRO_P81C, 5, m80p, 2, &out));
        assert(!sheng_pen_ble_decode_pressure_for_pid(SHENG_PEN_PID_FOCUS_PRO_P81C, 4, p81cMax, 14, &out));
    }}

    // 2. Lift-point freeze: releasing tip closes MouseUp & Digitizer at final contact point, not drifted hover.
    {{
        // Turn off One Euro stabilization so expected coordinates are exact.
        penMotionOptions = pen_motion_pack_v3(1000, 0, 0, PEN_KEY_SCROLL, PEN_KEY_UNDO, PEN_KEY_SPOTLIGHT);
        penKeymapOptions = penMotionOptions;

        NativeHidInput kbd, pointer, pen;
        keyboardDevice = &kbd;
        penPointerDevice = &pointer;

        // Touch down at (15000, 10000) -> HID (16125, 16126)
        gNowUs += 8000;
        assert(pen.sendPen(15000, 10000, 2400, 3, 5, -5));
        assert(pointer.reports.size() == 1);
        const unsigned contactX = u16le(pointer.reports.back(), 1);
        const unsigned contactY = u16le(pointer.reports.back(), 3);
        assert(pointer.reports.back()[0] == 1); // Left down
        assert(pen.reports.empty());            // Digitizer stays silent while pointer drags

        // Lift frame arrives with drifted hover coordinate (15600, 9400), pressure=0, flags=inRange(1).
        gNowUs += 8000;
        assert(pen.sendPen(15600, 9400, 0, 1, 5, -5));
        assert(pointer.reports.size() == 2);
        // MouseUp MUST land at exact final contact point, NOT the drifted hover coordinate!
        assert(pointer.reports.back()[0] == 0);
        assert(u16le(pointer.reports.back(), 1) == contactX);
        assert(u16le(pointer.reports.back(), 3) == contactY);
        // Digitizer lift transition also freezes at exact final contact point!
        assert(pen.reports.size() == 1);
        assert(pen.reports.back()[0] == 4 && pen.reports.back()[1] == 1);
        assert(u16le(pen.reports.back(), 2) == contactX);
        assert(u16le(pen.reports.back(), 4) == contactY);

        // Following hover frame moves freely to the new hover coordinate (16000, 9000).
        gNowUs += 8000;
        assert(pen.sendPen(16000, 9000, 0, 1, 0, 0));
        assert(pen.reports.size() == 2);
        assert(u16le(pen.reports.back(), 2) > contactX);
        assert(u16le(pen.reports.back(), 4) < contactY);

        // 3. 120 Hz button rising edge fires immediately without double-triggering on tick,
        // and out-of-range release (flags=0) must NOT clear held button state for penActionTick.
        gNowUs += 8000;
        // Focus key (bit 2 -> flags |= (4 << 2) = 0x10) pressed while in range -> Spotlight (Cmd+Space).
        assert(pen.sendPen(16000, 9000, 0, 1 | (4u << 2), 0, 0));
        assert(kbd.shortcuts.size() == 1);
        assert(kbd.shortcuts[0].first == 0x08 && kbd.shortcuts[0].second == 0x2c);

        // Subsequent penActionTick seeing the same held Focus key must NOT fire again.
        pen.dispatchPenButtonsOnLoop(4u, true);
        assert(kbd.shortcuts.size() == 1);

        // Pulling out of range sends synthetic flags=0 -> must NOT reset penPrevButtons!
        gNowUs += 8000;
        assert(pen.sendPen(16000, 9000, 0, 0, 0, 0));
        pen.dispatchPenButtonsOnLoop(4u, true);
        assert(kbd.shortcuts.size() == 1);

        // Releasing the button mid-air then pressing Key B (Undo = Cmd+Z) fires once cleanly.
        pen.dispatchPenButtonsOnLoop(0u, true);
        gNowUs += 8000;
        assert(pen.sendPen(16000, 9000, 0, 1 | (2u << 2), 0, 0));
        assert(kbd.shortcuts.size() == 2);
        assert(kbd.shortcuts[1].first == 0x08 && kbd.shortcuts[1].second == 0x1d);

        keyboardDevice = nullptr;
        penPointerDevice = nullptr;
    }}

    std::puts("PASS sendPen host regression: M80p/P81c pressure, lift-point freeze, 120 Hz button dedup");
    return 0;
}}
"""

with tempfile.TemporaryDirectory() as directory:
    src = pathlib.Path(directory) / "test_pen_send.cpp"
    exe = pathlib.Path(directory) / "test_pen_send"
    src.write_text(harness)
    subprocess.run([
        "xcrun", "--sdk", "macosx", "clang++", "-std=c++20", "-O1", "-g",
        "-Wall", "-Wextra", "-Werror", "-fsanitize=address,undefined",
        "-fno-omit-frame-pointer", str(src), "-o", str(exe)
    ], check=True)
    subprocess.run([str(exe)], check=True)
