#import <Cocoa/Cocoa.h>
#import <ServiceManagement/ServiceManagement.h>

#define T(en, tw, fr, uk) (@[ en, tw, fr, uk ][_language])
#import <CoreServices/CoreServices.h>
#import <WebKit/WebKit.h>

@interface Stage : NSObject <NSApplicationDelegate, NSWindowDelegate, WKScriptMessageHandler,
                             WKNavigationDelegate, NSMenuDelegate>
@property(strong) NSWindow *win;
@property(strong) WKWebView *view;
@property(strong) NSTask *engine;
@property(strong) NSFileHandle *input;
@property(strong) NSMutableData *buffer;
@property BOOL testing, writing, loaded, quitting;
@property FSEventStreamRef events;
@property(copy) NSArray<NSString *> *watched;
@property(strong) NSStatusItem *status;
@property NSUInteger language;
- (void)push:(NSString *)line;
@end

// A stream only schedules a rescan. A create notification cannot tell us
// which editor or source file produced an item. Never log its raw paths.
static void folderChanged(ConstFSEventStreamRef stream, void *context, size_t count, void *paths,
                          const FSEventStreamEventFlags flags[], const FSEventStreamEventId ids[]) {
    Stage *app = (__bridge Stage *)context;
    if (!app.quitting && app.events == stream)
        [app push:@"F"];
}

@implementation Stage
- (void)monitor:(NSArray<NSString *> *)paths {
    if ([_watched isEqualToArray:paths])
        return;
    if (_events) {
        FSEventStreamStop(_events);
        FSEventStreamInvalidate(_events);
        FSEventStreamRelease(_events);
        _events = NULL;
    }
    _watched = [paths copy];
    if (!paths.count || _testing)
        return;
    FSEventStreamContext ctx = {0, (__bridge void *)self, NULL, NULL, NULL};
    _events = FSEventStreamCreate(
        NULL, folderChanged, &ctx, (__bridge CFArrayRef)paths, kFSEventStreamEventIdSinceNow, 0.16,
        kFSEventStreamCreateFlagFileEvents | kFSEventStreamCreateFlagWatchRoot);
    if (_events) {
        FSEventStreamSetDispatchQueue(_events, dispatch_get_main_queue());
        if (!FSEventStreamStart(_events)) {
            FSEventStreamInvalidate(_events);
            FSEventStreamRelease(_events);
            _events = NULL; // The engine also checks periodically.
        }
    }
}
- (void)endTest:(BOOL)success {
    if (!_testing || _quitting)
        return;
    _quitting = YES;
    fprintf(stderr, "TidyStage native self-test %s\n", success ? "PASS 8/8" : "FAIL");
    [_input closeFile];
    if (_engine.running)
        [_engine waitUntilExit];
    exit(success ? 0 : 1);
}
- (void)reportFailure {
    if (_quitting)
        return;
    _writing = NO;
    if (_testing) {
        [self endTest:NO];
        return;
    }
    NSAlert *a = [NSAlert new];
    a.messageText = T(@"TidyStage stopped.", @"TidyStage 已停止。", @"TidyStage s’est arrêté.",
                      @"TidyStage зупинено.");
    a.informativeText =
        T(@"Keep the folder intact. Reopen TidyStage and review the last batch.",
          @"請保留原資料夾，重新開啟 TidyStage 後檢查上一批操作。",
          @"Conservez le dossier intact. Rouvrez TidyStage et vérifiez le dernier lot.",
          @"Залиште папку без змін. Відкрийте TidyStage і перевірте останню операцію.");
    [a runModal];
    [NSApp terminate:nil];
}
- (void)push:(NSString *)line {
    NSData *data = [[line stringByAppendingString:@"\n"] dataUsingEncoding:NSUTF8StringEncoding];
    @try {
        [_input writeData:data];
    } @catch (NSException *exception) {
        [self reportFailure];
    }
}
- (void)receiveData:(NSData *)d {
    [_buffer appendData:d];
    for (;;) {
        const char *start = _buffer.bytes;
        const char *breakpoint = _buffer.length ? memchr(start, 10, _buffer.length) : NULL;
        if (!breakpoint)
            break;
        NSUInteger size = (NSUInteger)(breakpoint - start);
        NSString *json = [[NSString alloc] initWithBytes:start
                                                  length:size
                                                encoding:NSUTF8StringEncoding];
        [_buffer replaceBytesInRange:NSMakeRange(0, size + 1) withBytes:NULL length:0];
        if ([json hasPrefix:@"{\"kind\":\"locateFile\""]) {
            NSDictionary *reply = [NSJSONSerialization
                JSONObjectWithData:[json dataUsingEncoding:NSUTF8StringEncoding]
                           options:0
                             error:nil];
            NSString *path = reply[@"path"];
            BOOL inside = NO;
            if ([path isKindOfClass:NSString.class])
                for (NSString *root in _watched) {
                    if ([path hasPrefix:[root stringByAppendingString:@"/"]]) {
                        inside = YES;
                        break;
                    }
                }
            if (!_testing && inside &&
                [path.stringByResolvingSymlinksInPath isEqualToString:path] &&
                [[NSFileManager defaultManager] fileExistsAtPath:path]) {
                [[NSWorkspace sharedWorkspace]
                    activateFileViewerSelectingURLs:@[ [NSURL fileURLWithPath:path] ]];
            }
            continue;
        }
        if (![json hasPrefix:@"{\"kind\":\"progress\""]) {
            NSDictionary *reply = [NSJSONSerialization
                JSONObjectWithData:[json dataUsingEncoding:NSUTF8StringEncoding]
                           options:0
                             error:nil];
            if ([reply[@"watches"] isKindOfClass:NSArray.class]) {
                NSMutableArray *paths = [NSMutableArray array];
                for (NSDictionary *entry in reply[@"watches"])
                    if ([entry[@"active"] boolValue])
                        [paths addObject:entry[@"path"]];
                [self monitor:paths];
            }
            if ([reply[@"locale"] isKindOfClass:NSString.class])
                [self useLanguage:reply[@"locale"]];
            if ([reply[@"kind"] isEqual:@"boot"])
                continue;
            if ([reply[@"kind"] isEqual:@"done"] || [reply[@"kind"] isEqual:@"error"])
                _writing = NO;
        }
        if (json.length)
            [_view evaluateJavaScript:[NSString stringWithFormat:@"window.receive(%@)", json]
                    completionHandler:nil];
    }
}
- (void)choose {
    if (_testing || _writing || !_loaded)
        return;
    NSOpenPanel *p = [NSOpenPanel openPanel];
    p.canChooseDirectories = YES;
    p.canChooseFiles = NO;
    p.canCreateDirectories = NO;
    p.allowsMultipleSelection = NO;
    p.resolvesAliases = NO;
    [p beginSheetModalForWindow:_win
              completionHandler:^(NSModalResponse r) {
                if (r == NSModalResponseOK && p.URL.isFileURL) {
                    NSData *j =
                        [NSJSONSerialization dataWithJSONObject:p.URL.path
                                                        options:NSJSONWritingFragmentsAllowed
                                                          error:nil];
                    [self
                        push:[@"D" stringByAppendingString:[[NSString alloc]
                                                               initWithData:j
                                                                   encoding:NSUTF8StringEncoding]]];
                }
              }];
}
- (void)userContentController:(WKUserContentController *)c
      didReceiveScriptMessage:(WKScriptMessage *)msg {
    if (!msg.frameInfo.mainFrame || ![msg.body isKindOfClass:[NSString class]])
        return;
    NSString *s = msg.body;
    if ([s isEqual:@"loginState"]) {
        [self sendLoginState:self.loginState];
        return;
    }
    if ([s isEqual:@"loginToggle"]) {
        [self toggleLogin:nil];
        return;
    }
    if ([s isEqual:@"choose"]) {
        [self choose];
        return;
    }
    if ([s isEqual:@"cancel"]) {
        [self push:@"C"];
        return;
    }
    if ([s isEqual:@"test-pass"] || [s isEqual:@"test-fail"]) {
        [self endTest:[s isEqual:@"test-pass"]];
        return;
    }
    if (![s hasPrefix:@"{"] || [s containsString:@"\n"] || [s containsString:@"\r"])
        return;
    if ([s hasPrefix:@"{\"op\":\"apply\""])
        _writing = YES;
    [self push:[@"Q" stringByAppendingString:s]];
}
- (void)webView:(WKWebView *)w
    decidePolicyForNavigationAction:(WKNavigationAction *)a
                    decisionHandler:(void (^)(WKNavigationActionPolicy))done {
    done(!_loaded && a.targetFrame.isMainFrame &&
                 [a.request.URL.absoluteString isEqual:@"about:blank"]
             ? WKNavigationActionPolicyAllow
             : WKNavigationActionPolicyCancel);
}
- (void)webView:(WKWebView *)w didFinishNavigation:(WKNavigation *)n {
    _loaded = YES;
    [self sendLoginState:self.loginState];
    if (_testing)
        [w evaluateJavaScript:@"void window.selfRun()"
            completionHandler:^(id result, NSError *err) {
              if (err && ![err.localizedDescription containsString:@"unsupported"])
                  fprintf(stderr, "WebKit %ld\n", (long)err.code);
            }];
}
- (void)webViewWebContentProcessDidTerminate:(WKWebView *)webView {
    [self reportFailure];
}
- (void)show:(id)sender {
    [NSApp setActivationPolicy:NSApplicationActivationPolicyRegular];
    if (_win.miniaturized)
        [_win deminiaturize:nil];
    [_win makeKeyAndOrderFront:nil];
    [NSApp activateIgnoringOtherApps:YES];
}
- (void)manage:(id)sender {
    [self show:sender];
    [_view evaluateJavaScript:@"if (!busy && !panel.open) submit(JSON.stringify({op:'watchList'}))"
            completionHandler:nil];
}
- (BOOL)applicationShouldHandleReopen:(NSApplication *)app hasVisibleWindows:(BOOL)visible {
    [self show:nil];
    return NO;
}
- (NSString *)loginState {
    if (@available(macOS 13.0, *)) {
        switch (SMAppService.mainAppService.status) {
        case SMAppServiceStatusEnabled:
            return @"on";
        case SMAppServiceStatusRequiresApproval:
            return @"approve";
        default:
            break;
        }
        NSString *parent = NSBundle.mainBundle.bundlePath.stringByDeletingLastPathComponent;
        if (![parent isEqual:@"/Applications"] &&
            ![parent isEqual:[NSHomeDirectory() stringByAppendingPathComponent:@"Applications"]])
            return @"install";
        return @"off";
    }
    return @"unsupported";
}
- (void)sendLoginState:(NSString *)status {
    if (_loaded)
        [_view evaluateJavaScript:[NSString stringWithFormat:@"window.setLogin?.('%@')", status]
                completionHandler:nil];
}
- (void)applicationDidBecomeActive:(NSNotification *)n {
    [self sendLoginState:self.loginState];
}
- (void)toggleLogin:(id)sender {
    if (_testing)
        return;
    if (@available(macOS 13.0, *)) {
        NSString *status = self.loginState;
        if ([status isEqual:@"approve"]) {
            [SMAppService openSystemSettingsLoginItems];
        } else if ([status isEqual:@"off"] || [status isEqual:@"on"]) {
            NSError *err = nil;
            SMAppService *app = SMAppService.mainAppService;
            BOOL ok = [status isEqual:@"on"] ? [app unregisterAndReturnError:&err]
                                             : [app registerAndReturnError:&err];
            if (!ok) {
                [self show:nil];
                NSAlert *alert = [NSAlert alertWithError:err];
                [alert beginSheetModalForWindow:_win completionHandler:nil];
            } else if ([self.loginState isEqual:@"approve"]) {
                [SMAppService openSystemSettingsLoginItems];
            }
        }
    }
    [self sendLoginState:self.loginState];
}
- (void)menuNeedsUpdate:(NSMenu *)menu {
    [menu removeAllItems];
    NSMenuItem * (^add)(NSString *, SEL) = ^NSMenuItem *(NSString *title, SEL action) {
      NSMenuItem *item = [menu addItemWithTitle:title action:action keyEquivalent:@""];
      item.target = self;
      return item;
    };
    add(T(@"Open TidyStage", @"開啟 TidyStage", @"Ouvrir TidyStage", @"Відкрити TidyStage"),
        @selector(show:));
    add([NSString stringWithFormat:@"%@  ·  %lu",
                                   T(@"Tracking", @"追蹤中", @"Suivi en cours", @"Відстеження"),
                                   (unsigned long)_watched.count],
        @selector(manage:));
    add(T(@"Manage Folders…", @"管理資料夾…", @"Gérer les dossiers…", @"Керувати папками…"),
        @selector(manage:));
    [menu addItem:[NSMenuItem separatorItem]];
    NSString *state = self.loginState;
    NSString *title =
        T(@"Open at Login", @"登入時開啟", @"Ouvrir à la connexion", @"Запускати після входу");
    if ([state isEqual:@"approve"])
        title = T(@"Allow in System Settings…", @"在「系統設定」中允許…",
                  @"Autoriser dans Réglages Système…", @"Дозволити в параметрах системи…");
    if ([state isEqual:@"install"])
        title = T(@"Move to Applications to enable login", @"請先移至「應用程式」",
                  @"Placer dans Applications pour activer", @"Спершу перемістіть у «Програми»");
    NSMenuItem *login = add(title, @selector(toggleLogin:));
    login.state = [state isEqual:@"on"] ? NSControlStateValueOn : NSControlStateValueOff;
    login.enabled = ![state isEqual:@"install"] && ![state isEqual:@"unsupported"];
    [menu addItem:[NSMenuItem separatorItem]];
    add(T(@"Quit TidyStage", @"結束 TidyStage", @"Quitter TidyStage", @"Завершити TidyStage"),
        @selector(terminate:))
        .target = NSApp;
}
- (void)installStatusItem {
    _status = [NSStatusBar.systemStatusBar statusItemWithLength:NSSquareStatusItemLength];
    NSImage *symbol = [NSImage imageWithSystemSymbolName:@"square.stack.3d.up"
                                accessibilityDescription:@"TidyStage"];
    symbol.template = YES;
    _status.button.image = symbol;
    _status.button.toolTip = @"TidyStage";
    NSMenu *menu = [NSMenu new];
    menu.delegate = self;
    menu.autoenablesItems = NO;
    _status.menu = menu;
}
- (void)useLanguage:(NSString *)code {
    NSUInteger index = [@[ @"en-US", @"zh-TW", @"fr-FR", @"uk-UA" ] indexOfObject:code];
    if (index == NSNotFound || _language == index)
        return;
    _language = index;
    [self mainMenu];
}
- (void)mainMenu {
    NSMenu *bar = [NSMenu new];
    [NSApp setMainMenu:bar];
    NSMenuItem *app = [bar addItemWithTitle:@"TidyStage" action:nil keyEquivalent:@""];
    app.submenu = [[NSMenu alloc] initWithTitle:@"TidyStage"];
    [app.submenu addItemWithTitle:T(@"About TidyStage", @"關於 TidyStage", @"À propos de TidyStage",
                                    @"Про TidyStage")
                           action:@selector(orderFrontStandardAboutPanel:)
                    keyEquivalent:@""];
    [app.submenu addItem:[NSMenuItem separatorItem]];
    [app.submenu addItemWithTitle:T(@"Hide TidyStage", @"隱藏 TidyStage", @"Masquer TidyStage",
                                    @"Сховати TidyStage")
                           action:@selector(hide:)
                    keyEquivalent:@"h"];
    [app.submenu addItemWithTitle:T(@"Quit TidyStage", @"結束 TidyStage", @"Quitter TidyStage",
                                    @"Завершити TidyStage")
                           action:@selector(terminate:)
                    keyEquivalent:@"q"];
    NSMenuItem *edit = [bar addItemWithTitle:T(@"Edit", @"編輯", @"Édition", @"Редагування")
                                      action:nil
                               keyEquivalent:@""];
    edit.submenu = [[NSMenu alloc] initWithTitle:T(@"Edit", @"編輯", @"Édition", @"Редагування")];
    [edit.submenu
        addItemWithTitle:T(@"Undo Typing", @"還原輸入", @"Annuler la saisie", @"Скасувати введення")
                  action:@selector(undo:)
           keyEquivalent:@"z"];
    [edit.submenu addItemWithTitle:T(@"Cut", @"剪下", @"Couper", @"Вирізати")
                            action:@selector(cut:)
                     keyEquivalent:@"x"];
    [edit.submenu addItemWithTitle:T(@"Copy", @"拷貝", @"Copier", @"Копіювати")
                            action:@selector(copy:)
                     keyEquivalent:@"c"];
    [edit.submenu addItemWithTitle:T(@"Paste", @"貼上", @"Coller", @"Вставити")
                            action:@selector(paste:)
                     keyEquivalent:@"v"];
    [edit.submenu addItemWithTitle:T(@"Select All", @"全選", @"Tout sélectionner", @"Вибрати все")
                            action:@selector(selectAll:)
                     keyEquivalent:@"a"];
    NSMenuItem *wind = [bar addItemWithTitle:T(@"Window", @"視窗", @"Fenêtre", @"Вікно")
                                      action:nil
                               keyEquivalent:@""];
    wind.submenu = [[NSMenu alloc] initWithTitle:T(@"Window", @"視窗", @"Fenêtre", @"Вікно")];
    [wind.submenu addItemWithTitle:T(@"Minimize", @"縮到最小", @"Réduire", @"Згорнути")
                            action:@selector(performMiniaturize:)
                     keyEquivalent:@"m"];
    [wind.submenu addItemWithTitle:T(@"Close", @"關閉", @"Fermer", @"Закрити")
                            action:@selector(performClose:)
                     keyEquivalent:@"w"];
}
- (void)applicationDidFinishLaunching:(NSNotification *)note {
    _testing = [NSProcessInfo.processInfo.arguments containsObject:@"--self-test"];

    NSAppleEventDescriptor *event = NSAppleEventManager.sharedAppleEventManager.currentAppleEvent;
    BOOL atLogin = (event.eventID == kAEOpenApplication &&
                    ([event paramDescriptorForKeyword:keyAEPropData].enumCodeValue ==
                         keyAELaunchedAsLogInItem ||
                     [event paramDescriptorForKeyword:keyAELaunchedAsLogInItem].booleanValue)) ||
                   [NSProcessInfo.processInfo.arguments containsObject:@"--background"];
    [self mainMenu];
    if (!_testing)
        [self installStatusItem];
    _buffer = [NSMutableData data];
    NSBundle *bundle = NSBundle.mainBundle;
    _engine = [NSTask new];
    _engine.executableURL = [bundle URLForAuxiliaryExecutable:@"StageEngine"];
    _engine.currentDirectoryURL = bundle.resourceURL;
    if (_testing)
        _engine.environment = @{@"TIDYSTAGE_TEST" : @"1"};
    NSPipe *i = [NSPipe pipe], *o = [NSPipe pipe];
    _input = i.fileHandleForWriting;
    _engine.standardInput = i;
    _engine.standardOutput = o;
    o.fileHandleForReading.readabilityHandler = ^(NSFileHandle *handle) {
      NSData *chunk = handle.availableData;
      if (!chunk.length) {
          handle.readabilityHandler = nil;
          return;
      }
      dispatch_async(dispatch_get_main_queue(), ^{
        [self receiveData:chunk];
      });
    };
    __weak Stage *weakSelf = self;
    _engine.terminationHandler = ^(NSTask *task) {
      dispatch_async(dispatch_get_main_queue(), ^{
        if (!weakSelf.quitting)
            [weakSelf reportFailure];
      });
    };
    NSError *error = nil;
    if (![_engine launchAndReturnError:&error]) {
        [self reportFailure];
        return;
    }
    // Restore observers even when WebKit defers loading a hidden view.
    if (!_testing)
        [self push:@"Q{\"op\":\"boot\"}"];
    WKWebViewConfiguration *conf = [WKWebViewConfiguration new];
    conf.websiteDataStore = WKWebsiteDataStore.nonPersistentDataStore;
    [conf.userContentController addScriptMessageHandler:self name:@"stage"];
    _view = [[WKWebView alloc] initWithFrame:NSMakeRect(0, 0, 1160, 782) configuration:conf];
    _view.navigationDelegate = self;
    _win = [[NSWindow alloc]
        initWithContentRect:_view.frame
                  styleMask:(NSWindowStyleMaskTitled | NSWindowStyleMaskResizable |
                             NSWindowStyleMaskClosable | NSWindowStyleMaskMiniaturizable)
                    backing:NSBackingStoreBuffered
                      defer:NO];
    _win.delegate = self;
    _win.title = @"TidyStage";
    _win.releasedWhenClosed = NO;
    _win.contentView = _view;
    _win.contentMinSize = NSMakeSize(820, 555);
    [_win center];
    NSString *page = [NSString stringWithContentsOfURL:[bundle URLForResource:@"app"
                                                                withExtension:@"html"]
                                              encoding:NSUTF8StringEncoding
                                                 error:nil];
    if (!page.length) {
        [self reportFailure];
        return;
    }
    [_view loadHTMLString:page baseURL:nil];
    if (!_testing) {
        if (!atLogin)
            [self show:nil];
    } else {
        dispatch_after(dispatch_time(DISPATCH_TIME_NOW, 35 * NSEC_PER_SEC),
                       dispatch_get_main_queue(), ^{
                         [self endTest:NO];
                       });
    }
}
- (BOOL)windowShouldClose:(NSWindow *)w {
    if (_writing)
        NSBeep();
    else {
        [_win orderOut:nil];
        [NSApp setActivationPolicy:NSApplicationActivationPolicyAccessory];
    }
    return NO;
}
- (NSApplicationTerminateReply)applicationShouldTerminate:(NSApplication *)app {
    return _writing ? NSTerminateCancel : NSTerminateNow;
}
- (BOOL)applicationShouldTerminateAfterLastWindowClosed:(NSApplication *)app {
    return NO;
}
- (void)applicationWillTerminate:(NSNotification *)note {
    _quitting = YES;
    [self monitor:@[]];
    if (_engine.running) {
        [self push:@"C"];
        [_input closeFile];
        [_engine waitUntilExit];
    }
}
@end
int main(int argc, const char *argv[]) {
    @autoreleasepool {
        Stage *stage = [Stage new];
        [NSApplication sharedApplication];
        [NSApp setActivationPolicy:NSApplicationActivationPolicyAccessory];
        NSApp.delegate = stage;
        [NSApp run];
    }
    return 0;
}
