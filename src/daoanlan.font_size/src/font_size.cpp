// font_size - PAL4 native MOD: runtime logical point-size override
//
// Zero-conflict seam on CEGUIBase.dll (SHA-256 24F48DC0...AED2D8):
//   Do NOT hook CEGUI::Font::constructor_impl (0x0B6120) directly, because
//   aither.dialogue_font hooks it to swap fonts and enable HD supersampling.
//   Instead, patch only the 4-byte rel32 displacement of the direct CALL inside
//   Font_xmlHandler::elementStart at RVA 0x0BA36D (E8 AE BD FF FF -> 0x0B6120).
//   After adjusting point_size for dialog_simsun / system / systemBold, forward
//   directly to constructor_impl so downstream hooks receive the updated size.
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#include <Windows.h>

#include <cstdarg>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>

#include "pal4mods/host.h"

namespace {

using ConstructorImplFn = void(__thiscall*)(
    void* self,
    const void* name,
    const void* filename,
    const void* resource_group,
    std::uint32_t point_size,
    std::uint32_t flags,
    const void* extra);

using StringCStrFn = const char*(__thiscall*)(const void* self);

constexpr std::uintptr_t kXmlCallSiteRva = 0x0BA36D;
constexpr const char* kConstructorImplExport =
    "?constructor_impl@Font@CEGUI@@AAEXABVString@2@00II0@Z";
constexpr const char* kStringCStrExport = "?c_str@String@CEGUI@@QBEPBDXZ";
constexpr const char* kClaimName = "daoanlan.font_size.xml_callsite";

const Pal4ModHostV1* g_host = nullptr;

ConstructorImplFn g_constructor_impl = nullptr;
StringCStrFn g_string_c_str = nullptr;
std::uint8_t* g_call_site = nullptr;
std::uint8_t g_saved_rel[4]{};
bool g_patched = false;
bool g_gave_up = false;

bool g_enabled = true;
std::uint32_t g_dialog_size = 16;       // 0 = keep original (20)
std::uint32_t g_system_size = 12;       // 0 = keep original (13)
std::uint32_t g_system_bold_size = 12;  // 0 = keep original (13)

void LogF(const char* fmt, ...) {
    if (!g_host || !g_host->log) return;
    char line[512]{};
    va_list args;
    va_start(args, fmt);
    std::vsnprintf(line, sizeof(line), fmt, args);
    va_end(args);
    g_host->log(g_host->context, 0, line);
}

std::string GetSettingRaw(const char* key) {
    if (!g_host || !g_host->get_setting) return {};
    char buffer[128]{};
    const std::uint32_t size =
        g_host->get_setting(g_host->context, key, buffer, sizeof(buffer));
    if (size == 0 || size > sizeof(buffer)) return {};
    return std::string(buffer);
}

bool ParseBoolSetting(const char* key, bool fallback) {
    const std::string raw = GetSettingRaw(key);
    if (raw.empty()) return fallback;
    if (raw == "true" || raw == "1") return true;
    if (raw == "false" || raw == "0") return false;
    return fallback;
}

std::uint32_t ParseSizeSetting(const char* key, std::uint32_t fallback) {
    const std::string raw = GetSettingRaw(key);
    if (raw.empty()) return fallback;
    char* end = nullptr;
    const long val = std::strtol(raw.c_str(), &end, 10);
    if (end == raw.c_str() || val < 0 || val > 48) return fallback;
    return static_cast<std::uint32_t>(val);
}

void ReloadSettings() {
    g_enabled = ParseBoolSetting("enabled", true);
    g_dialog_size = ParseSizeSetting("dialog_size", 16);
    g_system_size = ParseSizeSetting("system_size", 12);
    g_system_bold_size = ParseSizeSetting("system_bold_size", 12);
}

std::uint32_t ResolveConfiguredSize(const char* font_name) {
    if (!font_name || !*font_name) return 0;
    if (_stricmp(font_name, "dialog_simsun") == 0) return g_dialog_size;
    if (_stricmp(font_name, "system") == 0) return g_system_size;
    if (_stricmp(font_name, "systemBold") == 0) return g_system_bold_size;
    return 0;
}

void __fastcall Hook_XmlConstructorImpl(
    void* self,
    void* /*edx*/,
    const void* name,
    const void* filename,
    const void* resource_group,
    std::uint32_t point_size,
    std::uint32_t flags,
    const void* extra) {
    if (!g_constructor_impl) return;

    const char* font_name = (name && g_string_c_str) ? g_string_c_str(name) : nullptr;
    const std::uint32_t wanted = g_enabled ? ResolveConfiguredSize(font_name) : 0;
    if (wanted >= 6 && wanted <= 48 && wanted != point_size) {
        LogF("font_size: font=%s orig=%u -> new=%u",
             font_name ? font_name : "<null>", point_size, wanted);
        point_size = wanted;
    } else if (font_name && *font_name) {
        LogF("font_size: font=%s kept=%u", font_name, point_size);
    }

    g_constructor_impl(self, name, filename, resource_group, point_size, flags, extra);
}

bool WriteRel32(std::uint8_t* call_site, const std::uint8_t new_rel[4]) {
    DWORD old_protect = 0;
    if (!VirtualProtect(call_site + 1, 4, PAGE_EXECUTE_READWRITE, &old_protect)) {
        return false;
    }
    std::memcpy(call_site + 1, new_rel, 4);
    VirtualProtect(call_site + 1, 4, old_protect, &old_protect);
    FlushInstructionCache(GetCurrentProcess(), call_site, 5);
    return std::memcmp(call_site + 1, new_rel, 4) == 0;
}

bool EnsureHook() {
    if (g_patched) return true;
    if (g_gave_up) return false;

    const HMODULE cegui = GetModuleHandleA("CEGUIBase.dll");
    if (!cegui) return false;

    auto* const ctor = reinterpret_cast<ConstructorImplFn>(
        GetProcAddress(cegui, kConstructorImplExport));
    auto* const cstr = reinterpret_cast<StringCStrFn>(
        GetProcAddress(cegui, kStringCStrExport));
    if (!ctor || !cstr) {
        LogF("font_size: required CEGUIBase exports missing, skipping");
        g_gave_up = true;
        return false;
    }

    auto* const base = reinterpret_cast<std::uint8_t*>(cegui);
    auto* const call_site = base + kXmlCallSiteRva;
    if (call_site[0] != 0xE8) {
        LogF("font_size: RVA 0x%X opcode=0x%02X (expected 0xE8), skipping",
             static_cast<unsigned>(kXmlCallSiteRva), call_site[0]);
        g_gave_up = true;
        return false;
    }

    std::int32_t orig_rel = 0;
    std::memcpy(&orig_rel, call_site + 1, 4);
    const std::uintptr_t target =
        reinterpret_cast<std::uintptr_t>(call_site + 5) + orig_rel;
    if (target != reinterpret_cast<std::uintptr_t>(ctor)) {
        LogF("font_size: RVA 0x%X target mismatch (got 0x%X expected 0x%X), skipping",
             static_cast<unsigned>(kXmlCallSiteRva),
             static_cast<unsigned>(target - reinterpret_cast<std::uintptr_t>(base)),
             static_cast<unsigned>(
                 reinterpret_cast<std::uintptr_t>(ctor) -
                 reinterpret_cast<std::uintptr_t>(base)));
        g_gave_up = true;
        return false;
    }

    const std::intptr_t delta =
        reinterpret_cast<std::intptr_t>(&Hook_XmlConstructorImpl) -
        reinterpret_cast<std::intptr_t>(call_site + 5);
    const std::int32_t new_rel_i32 = static_cast<std::int32_t>(delta);
    std::uint8_t new_rel[4]{};
    std::memcpy(new_rel, &new_rel_i32, 4);

    std::memcpy(g_saved_rel, call_site + 1, 4);
    g_constructor_impl = ctor;
    g_string_c_str = cstr;
    g_call_site = call_site;

    if (!WriteRel32(call_site, new_rel)) {
        LogF("font_size: failed to patch call site at RVA 0x%X",
             static_cast<unsigned>(kXmlCallSiteRva));
        g_gave_up = true;
        return false;
    }

    g_patched = true;
    LogF("font_size: hooked XML callsite RVA 0x%X (dialog=%u system=%u bold=%u)",
         static_cast<unsigned>(kXmlCallSiteRva),
         g_dialog_size, g_system_size, g_system_bold_size);
    return true;
}

void RemoveHook() {
    if (!g_patched || !g_call_site) return;
    if (WriteRel32(g_call_site, g_saved_rel)) {
        LogF("font_size: restored XML callsite RVA 0x%X",
             static_cast<unsigned>(kXmlCallSiteRva));
    }
    g_patched = false;
}

std::int32_t PAL4_MOD_CALL OnEvent(void*, const Pal4ModEventV1* event) {
    if (!event) return 0;
    switch (event->event_id) {
    case PAL4_MOD_EVENT_BOOTSTRAP:
        ReloadSettings();
        LogF("font_size: bootstrap enabled=%d dialog=%u system=%u bold=%u",
             g_enabled ? 1 : 0, g_dialog_size, g_system_size, g_system_bold_size);
        if (g_enabled) EnsureHook();
        break;
    case PAL4_MOD_EVENT_SETTING: {
        const bool was_enabled = g_enabled;
        ReloadSettings();
        if (was_enabled && !g_enabled) {
            RemoveHook();
        } else if (!was_enabled && g_enabled) {
            EnsureHook();
        }
        break;
    }
    case PAL4_MOD_EVENT_FRAME:
        if (!g_patched && g_enabled && !g_gave_up) EnsureHook();
        break;
    default:
        break;
    }
    return 0;
}

}  // namespace

extern "C" __declspec(dllexport) std::int32_t PAL4_MOD_CALL
pal4_mod_register_v1(const Pal4ModHostV1* host) {
    if (!host || host->abi_version != PAL4_MOD_ABI_VERSION) return 0;
    if (host->claim && !host->claim(host->context, kClaimName)) {
        return 0;
    }

    g_host = host;
    ReloadSettings();
    LogF("font_size: registered enabled=%d dialog=%u system=%u bold=%u",
         g_enabled ? 1 : 0, g_dialog_size, g_system_size, g_system_bold_size);

    host->subscribe(host->context, PAL4_MOD_EVENT_BOOTSTRAP, PAL4_MOD_BEFORE, OnEvent, nullptr);
    host->subscribe(host->context, PAL4_MOD_EVENT_SETTING, PAL4_MOD_AFTER, OnEvent, nullptr);
    host->subscribe(host->context, PAL4_MOD_EVENT_FRAME, PAL4_MOD_AFTER, OnEvent, nullptr);

    if (g_enabled) EnsureHook();
    return 1;
}

BOOL WINAPI DllMain(HINSTANCE instance, DWORD reason, LPVOID) {
    if (reason == DLL_PROCESS_ATTACH) {
        DisableThreadLibraryCalls(instance);
    } else if (reason == DLL_PROCESS_DETACH) {
        RemoveHook();
    }
    return TRUE;
}
