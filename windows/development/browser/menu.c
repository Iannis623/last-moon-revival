/* Last Moon 0.4.2 (Win32, OGRE 1.7.4). Loaded by the staged Plugins.cfg.
 * Report only menu visibility on our own window. All OGRE access is on
 * the game's message thread. No framebuffer reads or global hooks.
 */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdint.h>
#include <string.h>

/* This OGRE build uses the 32-bit VC10 release string ABI. A long string
 * passed by const reference borrows static storage for the duration of getByName. */
struct overlay_name { union { const char *ptr; char small[16]; } storage; size_t length, capacity; };
static const char name[] = "GUIOverlay/LogonScreen";
static const struct overlay_name login = { {name}, sizeof(name)-1, sizeof(name)-1 };
_Static_assert(sizeof(void *) == 4 && sizeof(login) == 24, "Build for Win32");
typedef void *(__cdecl *get_manager_t)(void);
typedef void *(__thiscall *get_overlay_t)(void *, const struct overlay_name *);
typedef unsigned char (__thiscall *is_visible_t)(const void *);
static get_manager_t manager;
static get_overlay_t overlay;
static is_visible_t visible;
static UINT_PTR timer;
static HWND game;
static const WCHAR property[] = L"LastMoonRevival.LogonScreen.v1";

static BOOL CALLBACK find_game(HWND window, LPARAM ignored) {
    WCHAR title[64];
    (void)ignored;
    if (GetWindowTextW(window, title, 64) && !lstrcmpW(title, L"Last Moon") &&
        IsWindowVisible(window)) {
        game = window;
        return FALSE;
    }
    return TRUE;
}

static void CALLBACK poll_menu(HWND unused, UINT msg, UINT_PTR id, DWORD tick) {
    (void)unused; (void)msg; (void)tick;
    if (!timer || timer != id) return;
    if (!game || !IsWindow(game)) {
        game = NULL;
        EnumThreadWindows(GetCurrentThreadId(), find_game, 0);
        if (!game) return;
    }
    void *mgr = manager();
    void *menu = mgr ? overlay(mgr, &login) : NULL;
    if (menu) {
        HANDLE state = (HANDLE)(UINT_PTR)(visible(menu) ? 2 : 1);
        if (GetPropW(game, property) != state) SetPropW(game, property, state);
    }
}

__declspec(dllexport) void __cdecl dllStartPlugin(void) {
    HMODULE ogre = GetModuleHandleW(L"OgreMain.dll");
    if (!ogre || timer) return;
    manager = (get_manager_t)(void *)GetProcAddress(ogre, "?getSingletonPtr@OverlayManager@Ogre@@SAPAV12@XZ");
    overlay = (get_overlay_t)(void *)GetProcAddress(ogre,
        "?getByName@OverlayManager@Ogre@@QAEPAVOverlay@2@ABV?$basic_string@DU?$char_traits@D@std@@V?$allocator@D@2@@std@@@Z");
    visible = (is_visible_t)(void *)GetProcAddress(ogre, "?isVisible@Overlay@Ogre@@QBE_NXZ");
    if (manager && overlay && visible) timer = SetTimer(NULL, 0, 60, poll_menu);
}

__declspec(dllexport) void __cdecl dllStopPlugin(void) {
    if (timer) KillTimer(NULL, timer);
    timer = 0;
    if (game && IsWindow(game)) RemovePropW(game, property);
    game = NULL;
}
