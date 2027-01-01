// daoanlan.wordwrap - PAL4 RW 1.1 runtime Latin/Italian RichText word wrap
//
// Adjusts only RichText::TextGlyph::splitByWidth's call to CEGUI::Font::getCharAtPixel,
// leaving cursor hit-testing and font metrics untouched. CEGUI::String stores UTF-32.
// Static CRT (/MT): depends only on KERNEL32.dll.
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#include <windows.h>
#include <intrin.h>

#include <cstdint>
#include <cstdio>
#include <cstring>
#include <string>

#include <pal4mods/host.h>
#include "boundary.h"

namespace {

using MeasureFn = unsigned (__thiscall *)(void*, const void*, unsigned, float, float);

MeasureFn g_measure = nullptr;
void** g_slot = nullptr;
const Pal4ModHostV1* g_host = nullptr;
const BYTE* g_split_return = nullptr;
bool g_enabled = true;
bool g_installed = false;

static_assert(sizeof(void*) == 4);

void LogLine(std::uint32_t level, const char* msg) {
    if (g_host && g_host->log) {
        g_host->log(g_host->context, level, msg);
    }
}

bool ReadBoolSetting(const char* key, bool fallback) {
    if (!g_host || !g_host->get_setting) return fallback;
    char buf[64]{};
    const auto sz = g_host->get_setting(g_host->context, key, buf, sizeof(buf));
    if (sz == 0 || sz > sizeof(buf)) return fallback;
    const std::string raw(buf);
    if (raw == "true" || raw == "1") return true;
    if (raw == "false" || raw == "0") return false;
    return fallback;
}

unsigned __fastcall Fit(
    void* font,
    void* /*edx*/,
    const void* text,
    unsigned start,
    float width,
    float scale) {
    const auto fit = g_measure(font, text, start, width, scale);
    if (!g_enabled || _ReturnAddress() != g_split_return || start || !fit || !text) {
        return fit;
    }
    const auto str = static_cast<const unsigned*>(text);
    const auto len = str[0];
    const auto capacity = str[1];
    if (fit >= len || len > capacity || len > 65536) {
        return fit;
    }
    const auto s = capacity <= 32
        ? (str + 5)
        : *reinterpret_cast<const unsigned* const*>(str + 0x94 / 4);
    if (!s) {
        return fit;
    }
    return boundary(s, len, fit);
}

bool Install(HMODULE mod, HMODULE gui) {
    auto base = reinterpret_cast<BYTE*>(mod);
    auto dos = reinterpret_cast<IMAGE_DOS_HEADER*>(base);
    auto nt = reinterpret_cast<IMAGE_NT_HEADERS*>(base + dos->e_lfanew);
    if (nt->FileHeader.TimeDateStamp != 0x4fb0d8d1 ||
        nt->OptionalHeader.SizeOfImage != 0x21e000 ||
        reinterpret_cast<BYTE*>(
            GetProcAddress(mod, "?splitByWidth@TextGlyph@RichText@CEGUI@@UAEPAVGlyph@23@M@Z")) != base + 0x4b80) {
        return false;
    }

    constexpr BYTE code[] = {0x68, 0, 0, 0x80, 0x3f, 0x50, 0x6a, 0, 0x57, 0xff, 0x15};
    auto slot = reinterpret_cast<void**>(base + 0x165038);
    if (std::memcmp(base + 0x4bbf, code, sizeof(code)) != 0 ||
        std::memcmp(base + 0x4bca, &slot, sizeof(slot)) != 0 ||
        base[0x4bce] != 0x8b ||
        base[0x4bcf] != 0xf0) {
        return false;
    }

    auto measure = reinterpret_cast<MeasureFn>(
        GetProcAddress(gui, "?getCharAtPixel@Font@CEGUI@@QBEIABVString@2@IMM@Z"));
    if (!measure || *slot != reinterpret_cast<void*>(measure)) {
        return false;
    }

    DWORD old_protect = 0;
    DWORD unused = 0;
    if (!VirtualProtect(slot, sizeof(void*), PAGE_READWRITE, &old_protect)) {
        return false;
    }
    g_measure = measure;
    g_slot = slot;
    g_split_return = base + 0x4bce;
    auto prev = InterlockedCompareExchangePointer(
        slot,
        reinterpret_cast<void*>(&Fit),
        reinterpret_cast<void*>(measure));
    VirtualProtect(slot, sizeof(void*), old_protect, &unused);

    if (prev != reinterpret_cast<void*>(measure)) {
        g_measure = nullptr;
        g_slot = nullptr;
        g_split_return = nullptr;
        return false;
    }
    g_installed = true;
    return true;
}

void RestoreSlot() {
    if (!g_installed || !g_slot || !g_measure) return;
    DWORD old_protect = 0;
    DWORD unused = 0;
    if (VirtualProtect(g_slot, sizeof(void*), PAGE_READWRITE, &old_protect)) {
        InterlockedCompareExchangePointer(
            g_slot,
            reinterpret_cast<void*>(g_measure),
            reinterpret_cast<void*>(&Fit));
        VirtualProtect(g_slot, sizeof(void*), old_protect, &unused);
    }
    g_installed = false;
}

std::int32_t PAL4_MOD_CALL OnEvent(void*, const Pal4ModEventV1* event) {
    if (!event) return 0;
    if (event->event_id == PAL4_MOD_EVENT_SETTING) {
        g_enabled = ReadBoolSetting("enabled", true);
        LogLine(0, g_enabled ? "wordwrap: enabled" : "wordwrap: disabled (live)");
        return 0;
    }
    if (event->event_id == PAL4_MOD_EVENT_FRAME) {
        static bool attempted = false;
        if (attempted) return 0;
        auto mod = GetModuleHandleW(L"OIRAMLOOK.dll");
        auto gui = GetModuleHandleW(L"CEGUIBase.dll");
        if (!mod || !gui) return 0;
        attempted = true;
        const bool ok = Install(mod, gui);
        LogLine(
            ok ? 0 : 2,
            ok ? (g_enabled ? "wordwrap: enabled (Latin/Italian boundaries)" : "wordwrap: hooked (currently disabled)")
               : "wordwrap: incompatible OIRAMLOOK/CEGUIBase layout, skipped");
    }
    return 0;
}

}  // namespace

extern "C" __declspec(dllexport) std::int32_t PAL4_MOD_CALL
pal4_mod_register_v1(const Pal4ModHostV1* host) {
    if (!host || host->abi_version != PAL4_MOD_ABI_VERSION ||
        host->struct_size < PAL4_MOD_HOST_V1_BASE_SIZE ||
        !host->log || !host->subscribe || !host->claim ||
        !host->claim(host->context, "richtext.wordwrap")) {
        return 0;
    }
    g_host = host;
    g_enabled = ReadBoolSetting("enabled", true);
    host->subscribe(host->context, PAL4_MOD_EVENT_SETTING, PAL4_MOD_AFTER, OnEvent, nullptr);
    return host->subscribe(host->context, PAL4_MOD_EVENT_FRAME, PAL4_MOD_AFTER, OnEvent, nullptr);
}

BOOL WINAPI DllMain(HINSTANCE instance, DWORD reason, LPVOID) {
    if (reason == DLL_PROCESS_ATTACH) {
        DisableThreadLibraryCalls(instance);
    } else if (reason == DLL_PROCESS_DETACH) {
        RestoreSlot();
    }
    return TRUE;
}
