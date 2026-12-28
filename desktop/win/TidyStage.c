/* Windows 10/11 host. Only the native dialog can send a D (directory) record. */
#define UNICODE
#define _UNICODE
#define CINTERFACE
#define COBJMACROS
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <shlobj.h>
#include <shobjidl.h>
#include <shellapi.h>
#include <wchar.h>
#include <stdio.h>
#include <stdint.h>
#include <WebView2.h>
#define REPLY (WM_APP + 10)
#define FAILED_ENGINE (WM_APP + 11)
#define MAXP 32768
static HWND wnd;
static ICoreWebView2Controller *controller;
static ICoreWebView2 *view;
static wchar_t root[MAXP], browser[MAXP];
static HANDLE engine, writer, reader;
static BOOL testing, writing, started, closed, initialDocument;
// Test diagnostics are numeric only. Never include working paths or file data.
enum { WAIT_CONTROLLER = 10, WAIT_DOCUMENT, WAIT_BRIDGE, WAIT_ENGINE, WAIT_SAMPLE };
static int pendingStep = WAIT_CONTROLLER;
static void stop(int code) {
    if (closed)
        return;
    closed = TRUE;
    if (writer) {
        CloseHandle(writer);
        writer = NULL;
    }
    if (engine)
        WaitForSingleObject(engine, 4000);
    if (controller)
        ICoreWebView2Controller_Close(controller);
    DestroyWindow(wnd);
    PostQuitMessage(code);
}
static void trouble(LPCWSTR text) {
    if (!testing && !closed)
        MessageBoxW(wnd, text, L"TidyStage", MB_OK | MB_ICONERROR);
    stop(1);
}
static wchar_t *wide(const char *s) {
    int n = MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, s, -1, NULL, 0);
    wchar_t *v = n ? calloc(n, sizeof(wchar_t)) : NULL;
    if (v)
        MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, s, -1, v, n);
    return v;
}
static void push(wchar_t prefix, const wchar_t *line) {
    if (!writer)
        return;
    int n = WideCharToMultiByte(CP_UTF8, 0, line, -1, NULL, 0, NULL, NULL);
    char *buf = malloc((SIZE_T)n + 2);
    if (!buf)
        return;
    buf[0] = (char)prefix;
    WideCharToMultiByte(CP_UTF8, 0, line, -1, buf + 1, n, NULL, NULL);
    buf[n] = '\n';
    DWORD wrote = 0;
    if (!WriteFile(writer, buf, n + 1, &wrote, NULL) || wrote != (DWORD)n + 1)
        PostMessageW(wnd, FAILED_ENGINE, 0, 0);
    free(buf);
}
static DWORD WINAPI pump(void *unused) {
    char chunk[16384];
    DWORD n;
    size_t size = 0, capacity = 32768;
    char *line = malloc(capacity);
    if (!line)
        return 1;
    while (ReadFile(reader, chunk, sizeof(chunk), &n, NULL) && n) {
        for (DWORD i = 0; i < n; i++) {
            if (chunk[i] == '\r')
                continue;
            if (chunk[i] == '\n') {
                line[size] = 0;
                wchar_t *w = wide(line);
                if (w && !PostMessageW(wnd, REPLY, 0, (LPARAM)w))
                    free(w);
                size = 0;
            } else {
                if (size + 2 > capacity) {
                    capacity *= 2;
                    char *b = realloc(line, capacity);
                    if (!b) {
                        free(line);
                        PostMessageW(wnd, FAILED_ENGINE, 0, 0);
                        return 1;
                    }
                    line = b;
                }
                line[size++] = chunk[i];
            }
        }
    }
    free(line);
    PostMessageW(wnd, FAILED_ENGINE, 0, 0);
    return 0;
}
static BOOL launch(void) {
    HANDLE inR, outW;
    SECURITY_ATTRIBUTES sec = {sizeof(SECURITY_ATTRIBUTES), NULL, TRUE};
    if (!CreatePipe(&inR, &writer, &sec, 0) || !CreatePipe(&reader, &outW, &sec, 0))
        return FALSE;
    if (!SetHandleInformation(writer, HANDLE_FLAG_INHERIT, 0) ||
        !SetHandleInformation(reader, HANDLE_FLAG_INHERIT, 0))
        return FALSE;
    STARTUPINFOW si = {.cb = sizeof(STARTUPINFOW), .dwFlags = STARTF_USESTDHANDLES};
    si.hStdInput = inR;
    si.hStdOutput = outW;
    si.hStdError = CreateFileW(L"NUL", GENERIC_WRITE, FILE_SHARE_WRITE | FILE_SHARE_READ, &sec,
                               OPEN_EXISTING, 0, NULL);
    PROCESS_INFORMATION pi = {0};
    wchar_t exe[MAXP], args[MAXP];
    if (swprintf(exe, MAXP, L"%ls\\runtime\\python.exe", root) < 0 ||
        swprintf(args, MAXP, L"\"%ls\" -I -B -S -m worker", exe) < 0)
        return FALSE;
    BOOL result =
        CreateProcessW(exe, args, NULL, NULL, TRUE, CREATE_NO_WINDOW, NULL, root, &si, &pi);
    CloseHandle(inR);
    CloseHandle(outW);
    CloseHandle(si.hStdError);
    if (!result)
        return FALSE;
    CloseHandle(pi.hThread);
    engine = pi.hProcess;
    HANDLE t = CreateThread(NULL, 0, pump, NULL, 0, NULL);
    if (!t)
        return FALSE;
    CloseHandle(t);
    return TRUE;
}
static void choose(void) {
    if (testing || writing)
        return;
    IFileOpenDialog *dialog = NULL;
    if (FAILED(CoCreateInstance(&CLSID_FileOpenDialog, NULL, CLSCTX_INPROC_SERVER,
                                &IID_IFileOpenDialog, (void **)&dialog)))
        return;
    DWORD options = 0;
    IFileOpenDialog_GetOptions(dialog, &options);
    IFileOpenDialog_SetOptions(dialog, options | FOS_PICKFOLDERS | FOS_FORCEFILESYSTEM |
                                           FOS_DONTADDTORECENT | FOS_NOCHANGEDIR |
                                           FOS_PATHMUSTEXIST);
    if (SUCCEEDED(IFileOpenDialog_Show(dialog, wnd))) {
        IShellItem *item = NULL;
        if (SUCCEEDED(IFileOpenDialog_GetResult(dialog, &item))) {
            PWSTR path = NULL;
            if (SUCCEEDED(IShellItem_GetDisplayName(item, SIGDN_FILESYSPATH, &path))) {
                size_t n = wcslen(path);
                wchar_t *encoded = calloc(2 * n + 3, sizeof(wchar_t));
                if (encoded && !wcspbrk(path, L"\"\n\r\t")) {
                    size_t k = 0;
                    encoded[k++] = '"';
                    for (size_t j = 0; j < n; j++) {
                        if (path[j] == '\\')
                            encoded[k++] = '\\';
                        encoded[k++] = path[j];
                    }
                    encoded[k++] = '"';
                    push('D', encoded);
                }
                free(encoded);
                CoTaskMemFree(path);
            }
            IShellItem_Release(item);
        }
    }
    IFileOpenDialog_Release(dialog);
}
static void resize(void) {
    if (controller) {
        RECT r;
        GetClientRect(wnd, &r);
        ICoreWebView2Controller_put_Bounds(controller, r);
    }
}
static LRESULT CALLBACK proc(HWND h, UINT m, WPARAM a, LPARAM b) {
    switch (m) {
    case WM_SIZE:
        resize();
        return 0;
    case WM_DPICHANGED: {
        RECT *r = (RECT *)b;
        SetWindowPos(h, NULL, r->left, r->top, r->right - r->left, r->bottom - r->top,
                     SWP_NOZORDER | SWP_NOACTIVATE);
        return 0;
    }
    case WM_GETMINMAXINFO: {
        UINT dpi = GetDpiForWindow(h);
        MINMAXINFO *mm = (MINMAXINFO *)b;
        mm->ptMinTrackSize = (POINT){MulDiv(840, dpi, 96), MulDiv(610, dpi, 96)};
        return 0;
    }
    case WM_SETFOCUS:
        if (controller)
            ICoreWebView2Controller_MoveFocus(controller,
                                              COREWEBVIEW2_MOVE_FOCUS_REASON_PROGRAMMATIC);
        return 0;
    case REPLY: {
        wchar_t *json = (wchar_t *)b;
        if (!wcsstr(json, L"\"kind\":\"progress\""))
            writing = FALSE;
        if (view && FAILED(ICoreWebView2_PostWebMessageAsJson(view, json))) {
            free(json);
            PostMessageW(wnd, FAILED_ENGINE, 0, 0);
            return 0;
        }
        if (testing && !started && wcsstr(json, L"\"kind\":\"hello\"")) {
            started = TRUE;
            pendingStep = WAIT_SAMPLE;
            if (FAILED(ICoreWebView2_ExecuteScript(view, L"void window.selfRun()", NULL)))
                PostMessageW(wnd, FAILED_ENGINE, 0, 0);
        }
        free(json);
        return 0;
    }
    case WM_TIMER:
        if (testing && a == 1)
            stop(pendingStep);
        return 0;
    case FAILED_ENGINE:
        if (!closed)
            trouble(L"The local engine stopped. Keep the original folder and history. Review Undo "
                    L"when reopening.");
        return 0;
    case WM_CLOSE:
        if (writing)
            MessageBeep(MB_ICONWARNING);
        else
            stop(0);
        return 0;
    }
    return DefWindowProcW(h, m, a, b);
}
#define CALLBACK_OBJECT(T, N, ID)                                                                  \
    static HRESULT STDMETHODCALLTYPE N##Query(T *self, REFIID key, void **dest) {                  \
        IID iid;                                                                                   \
        IIDFromString(ID, &iid);                                                                   \
        if (!dest)                                                                                 \
            return E_POINTER;                                                                      \
        *dest = NULL;                                                                              \
        if (IsEqualIID(key, &iid) || IsEqualIID(key, &IID_IUnknown)) {                             \
            *dest = self;                                                                          \
            return S_OK;                                                                           \
        }                                                                                          \
        return E_NOINTERFACE;                                                                      \
    }                                                                                              \
    static ULONG STDMETHODCALLTYPE N##Ref(T *self) { return 2; }                                   \
    static ULONG STDMETHODCALLTYPE N##Release(T *self) { return 1; }                               \
    static T##Vtbl N##Table = {N##Query, N##Ref, N##Release, N##Invoke};                           \
    static T N = {&N##Table}

static HRESULT STDMETHODCALLTYPE bridgeInvoke(ICoreWebView2WebMessageReceivedEventHandler *self,
                                              ICoreWebView2 *sender,
                                              ICoreWebView2WebMessageReceivedEventArgs *args) {
    LPWSTR s = NULL;
    if (!started)
        pendingStep = WAIT_ENGINE;
    if (SUCCEEDED(ICoreWebView2WebMessageReceivedEventArgs_TryGetWebMessageAsString(args, &s)) &&
        s) {
        if (!wcscmp(s, L"choose"))
            PostMessageW(wnd, WM_COMMAND, 100, 0);
        else if (!wcscmp(s, L"cancel"))
            push('C', L"");
        else if (testing && !wcscmp(s, L"test-pass"))
            PostMessageW(wnd, WM_CLOSE, 0, 0);
        else if (testing && !wcscmp(s, L"test-fail"))
            PostMessageW(wnd, FAILED_ENGINE, 0, 0);
        else if (s[0] == '{' && !wcspbrk(s, L"\r\n")) {
            if (wcsstr(s, L"\"op\":\"apply\""))
                writing = TRUE;
            push('Q', s);
        }
        CoTaskMemFree(s);
    }
    return S_OK;
}
CALLBACK_OBJECT(ICoreWebView2WebMessageReceivedEventHandler, bridge,
                L"{57213f19-00e6-49fa-8e07-898ea01ecbd2}");
static HRESULT STDMETHODCALLTYPE guardInvoke(ICoreWebView2NavigationStartingEventHandler *self,
                                             ICoreWebView2 *sender,
                                             ICoreWebView2NavigationStartingEventArgs *args) {
    PWSTR uri = NULL;
    // NavigateToString can report a data URL during NavigationStarting even
    // though the loaded document has about:blank as its origin. Only our first
    // in-memory navigation is allowed. Block all following navigations.
    BOOL allow = initialDocument &&
        SUCCEEDED(ICoreWebView2NavigationStartingEventArgs_get_Uri(args, &uri)) && uri &&
        (!wcscmp(uri, L"about:blank") ||
         !_wcsnicmp(uri, L"data:text/html;", 15) ||
         !_wcsnicmp(uri, L"data:text/html,", 15));
    initialDocument = FALSE;
    if (!allow)
        ICoreWebView2NavigationStartingEventArgs_put_Cancel(args, TRUE);
    else
        pendingStep = WAIT_BRIDGE;
    if (uri)
        CoTaskMemFree(uri);
    return S_OK;
}
CALLBACK_OBJECT(ICoreWebView2NavigationStartingEventHandler, guard,
                L"{9adbe429-f36d-432b-9ddc-f8881fbd76e3}");
static HRESULT STDMETHODCALLTYPE
createdInvoke(ICoreWebView2CreateCoreWebView2ControllerCompletedHandler *self, HRESULT result,
              ICoreWebView2Controller *ctrl) {
    if (FAILED(result) || !ctrl) {
        PostMessageW(wnd, FAILED_ENGINE, 0, 0);
        return E_FAIL;
    }
    controller = ctrl;
    ICoreWebView2Controller_AddRef(ctrl);
    ICoreWebView2Controller_get_CoreWebView2(ctrl, &view);
    if (!view) {
        PostMessageW(wnd, FAILED_ENGINE, 0, 0);
        return E_FAIL;
    }
    ICoreWebView2Settings *settings = NULL;
    ICoreWebView2_get_Settings(view, &settings);
    if (settings) {
        ICoreWebView2Settings_put_AreDefaultContextMenusEnabled(settings, FALSE);
        ICoreWebView2Settings_put_AreDevToolsEnabled(settings, FALSE);
        ICoreWebView2Settings_put_IsStatusBarEnabled(settings, FALSE);
        ICoreWebView2Settings_Release(settings);
    }
    EventRegistrationToken token;
    if (FAILED(ICoreWebView2_add_WebMessageReceived(view, &bridge, &token)) ||
        FAILED(ICoreWebView2_add_NavigationStarting(view, &guard, &token))) {
        PostMessageW(wnd, FAILED_ENGINE, 0, 0);
        return E_FAIL;
    }
    resize();
    ICoreWebView2Controller_put_IsVisible(ctrl, TRUE);
    wchar_t path[MAXP];
    swprintf(path, MAXP, L"%ls\\runtime\\app.html", root);
    FILE *file = _wfopen(path, L"rb");
    if (!file) {
        PostMessageW(wnd, FAILED_ENGINE, 0, 0);
        return E_FAIL;
    }
    fseek(file, 0, SEEK_END);
    long n = ftell(file);
    rewind(file);
    char *data = n > 0 && n < 1000000 ? calloc(1, n + 1) : NULL;
    if (!data || fread(data, 1, n, file) != (size_t)n) {
        fclose(file);
        free(data);
        PostMessageW(wnd, FAILED_ENGINE, 0, 0);
        return E_FAIL;
    }
    fclose(file);
    wchar_t *html = wide(data);
    free(data);
    initialDocument = TRUE;
    pendingStep = WAIT_DOCUMENT;
    if (!html || FAILED(ICoreWebView2_NavigateToString(view, html)))
        PostMessageW(wnd, FAILED_ENGINE, 0, 0);
    free(html);
    return S_OK;
}
CALLBACK_OBJECT(ICoreWebView2CreateCoreWebView2ControllerCompletedHandler, created,
                L"{6c4819f3-c9b7-4260-8127-c9f5bde7f68c}");
static HRESULT STDMETHODCALLTYPE
readyInvoke(ICoreWebView2CreateCoreWebView2EnvironmentCompletedHandler *self, HRESULT result,
            ICoreWebView2Environment *env) {
    if (FAILED(result) || !env ||
        FAILED(ICoreWebView2Environment_CreateCoreWebView2Controller(env, wnd, &created))) {
        PostMessageW(wnd, FAILED_ENGINE, 0, 0);
        return E_FAIL;
    }
    return S_OK;
}
CALLBACK_OBJECT(ICoreWebView2CreateCoreWebView2EnvironmentCompletedHandler, ready,
                L"{4e8a3389-c9d8-4bd2-b6b5-124fee6cc14d}");
typedef HRESULT(WINAPI *CreateEnv)(PCWSTR, PCWSTR, ICoreWebView2EnvironmentOptions *,
                                   ICoreWebView2CreateCoreWebView2EnvironmentCompletedHandler *);
int WINAPI WinMain(HINSTANCE instance, HINSTANCE prev, LPSTR cmd, int show) {
    testing = strstr(cmd, "--self-test") != NULL;
    if (testing && !SetEnvironmentVariableW(L"TIDYSTAGE_TEST", L"1"))
        return 1;
    SetDefaultDllDirectories(LOAD_LIBRARY_SEARCH_SYSTEM32);
    SetProcessDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2);
    CoInitializeEx(NULL, COINIT_APARTMENTTHREADED);
    if (GetModuleFileNameW(NULL, root, MAXP) >= MAXP - 80)
        return 1;
    wchar_t *slash = wcsrchr(root, '\\');
    if (!slash)
        return 1;
    *slash = 0;
    WNDCLASSW cls = {0};
    cls.lpfnWndProc = proc;
    cls.hInstance = instance;
    cls.hCursor = LoadCursorW(NULL, IDC_ARROW);
    cls.hIcon = LoadIconW(instance, MAKEINTRESOURCEW(1));
    cls.lpszClassName = L"TidyStageDesktop";
    cls.hbrBackground = (HBRUSH)(COLOR_WINDOW + 1);
    RegisterClassW(&cls);
    RECT work;
    SystemParametersInfoW(SPI_GETWORKAREA, 0, &work, 0);
    int dpi = GetDpiForSystem(), w = min(work.right - work.left, MulDiv(1176, dpi, 96)),
        h = min(work.bottom - work.top, MulDiv(820, dpi, 96));
    wnd = CreateWindowW(cls.lpszClassName, L"TidyStage", WS_OVERLAPPEDWINDOW,
                        (work.left + work.right - w) / 2, (work.top + work.bottom - h) / 2, w, h,
                        NULL, NULL, instance, NULL);
    if (!wnd)
        return 1;
    // Give WebView2 a visible surface during the smoke test, without taking focus.
    ShowWindow(wnd, testing ? SW_SHOWNOACTIVATE : SW_SHOW);
    if (testing)
        SetTimer(wnd, 1, 45000, NULL);
    wchar_t path[MAXP];
    swprintf(path, MAXP, L"%ls\\runtime\\WebView2Loader.dll", root);
    HMODULE sdk =
        LoadLibraryExW(path, NULL, LOAD_LIBRARY_SEARCH_DLL_LOAD_DIR | LOAD_LIBRARY_SEARCH_SYSTEM32);
    CreateEnv create =
        sdk ? (CreateEnv)GetProcAddress(sdk, "CreateCoreWebView2EnvironmentWithOptions") : NULL;
    DWORD len = GetEnvironmentVariableW(L"LOCALAPPDATA", browser, MAXP);
    if (!len || len > MAXP - 60)
        return 1;
    wcscat(browser, L"\\TidyStage");
    CreateDirectoryW(browser, NULL);
    wcscat(browser, L"\\WebView2");
    if (!create || FAILED(create(NULL, browser, NULL, &ready))) {
        trouble(L"Install Microsoft Edge WebView2 Runtime, then reopen TidyStage.");
        return 1;
    }
    if (!launch()) {
        trouble(L"Extract the entire ZIP folder before opening TidyStage.");
        return 1;
    }
    MSG msg = {0};
    while (GetMessageW(&msg, NULL, 0, 0) > 0) {
        if (msg.message == WM_COMMAND && msg.wParam == 100 && msg.hwnd == wnd) {
            choose();
            continue;
        }
        TranslateMessage(&msg);
        DispatchMessageW(&msg);
    }
    if (view)
        ICoreWebView2_Release(view);
    if (controller)
        ICoreWebView2Controller_Release(controller);
    CoUninitialize();
    return (int)msg.wParam;
}