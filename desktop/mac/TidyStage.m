#import <Cocoa/Cocoa.h>
#import <CoreServices/CoreServices.h>
#import <WebKit/WebKit.h>

@interface Stage : NSObject <NSApplicationDelegate, NSWindowDelegate, WKScriptMessageHandler,
                             WKNavigationDelegate>
@property(strong) NSWindow *win;
@property(strong) WKWebView *view;
@property(strong) NSTask *engine;
@property(strong) NSFileHandle *input;
@property(strong) NSMutableData *buffer;
@property BOOL testing, writing, loaded, quitting;
@property FSEventStreamRef events;
@property(copy) NSString *watched;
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
- (void)monitor:(NSString *)path {
    if ([_watched isEqualToString:path])
        return;
    if (_events) {
        FSEventStreamStop(_events);
        FSEventStreamInvalidate(_events);
        FSEventStreamRelease(_events);
        _events = NULL;
    }
    _watched = [path copy];
    if (!path.length || _testing)
        return;
    FSEventStreamContext ctx = {0, (__bridge void *)self, NULL, NULL, NULL};
    _events = FSEventStreamCreate(
        NULL, folderChanged, &ctx, (__bridge CFArrayRef) @[ path ], kFSEventStreamEventIdSinceNow,
        0.16, kFSEventStreamCreateFlagFileEvents | kFSEventStreamCreateFlagWatchRoot);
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
    a.messageText = @"TidyStage could not continue.";
    a.informativeText = @"Keep the folder and its hidden history intact. Reopen TidyStage and "
                        @"review the latest batch before retrying.";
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
            if (!_testing && _watched.length && [path isKindOfClass:[NSString class]] &&
                [path hasPrefix:[_watched stringByAppendingString:@"/"]] &&
                [path.stringByResolvingSymlinksInPath isEqualToString:path] &&
                [[NSFileManager defaultManager] fileExistsAtPath:path]) {
                [[NSWorkspace sharedWorkspace]
                    activateFileViewerSelectingURLs:@[ [NSURL fileURLWithPath:path] ]];
            }
            continue;
        }
        if ([json hasPrefix:@"{\"kind\":\"folder\""] || [json hasPrefix:@"{\"kind\":\"version"] ||
            [json hasPrefix:@"{\"kind\":\"error\""]) {
            NSDictionary *reply = [NSJSONSerialization
                JSONObjectWithData:[json dataUsingEncoding:NSUTF8StringEncoding]
                           options:0
                             error:nil];
            if (reply[@"recording"])
                [self monitor:[reply[@"recording"] boolValue] ? reply[@"folder"] : @""];
        }
        if (![json hasPrefix:@"{\"kind\":\"progress\""] &&
            ![json hasPrefix:@"{\"kind\":\"versionView\""])
            _writing = NO;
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
- (void)applicationDidFinishLaunching:(NSNotification *)note {
    _testing = [NSProcessInfo.processInfo.arguments containsObject:@"--self-test"];
    NSMenu *bar = [NSMenu new];
    [NSApp setMainMenu:bar];
    NSMenuItem *app = [bar addItemWithTitle:@"TidyStage" action:nil keyEquivalent:@""];
    app.submenu = [[NSMenu alloc] initWithTitle:@"TidyStage"];
    [app.submenu addItemWithTitle:@"About TidyStage"
                           action:@selector(orderFrontStandardAboutPanel:)
                    keyEquivalent:@""];
    [app.submenu addItem:[NSMenuItem separatorItem]];
    [app.submenu addItemWithTitle:@"Hide TidyStage" action:@selector(hide:) keyEquivalent:@"h"];
    [app.submenu addItemWithTitle:@"Quit TidyStage"
                           action:@selector(terminate:)
                    keyEquivalent:@"q"];
    NSMenuItem *edit = [bar addItemWithTitle:@"Edit" action:nil keyEquivalent:@""];
    edit.submenu = [[NSMenu alloc] initWithTitle:@"Edit"];
    [edit.submenu addItemWithTitle:@"Undo Typing" action:@selector(undo:) keyEquivalent:@"z"];
    [edit.submenu addItemWithTitle:@"Cut" action:@selector(cut:) keyEquivalent:@"x"];
    [edit.submenu addItemWithTitle:@"Copy" action:@selector(copy:) keyEquivalent:@"c"];
    [edit.submenu addItemWithTitle:@"Paste" action:@selector(paste:) keyEquivalent:@"v"];
    [edit.submenu addItemWithTitle:@"Select All" action:@selector(selectAll:) keyEquivalent:@"a"];
    NSMenuItem *wind = [bar addItemWithTitle:@"Window" action:nil keyEquivalent:@""];
    wind.submenu = [[NSMenu alloc] initWithTitle:@"Window"];
    [wind.submenu addItemWithTitle:@"Minimize"
                            action:@selector(performMiniaturize:)
                     keyEquivalent:@"m"];
    [wind.submenu addItemWithTitle:@"Close" action:@selector(performClose:) keyEquivalent:@"w"];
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
        [_win makeKeyAndOrderFront:nil];
        [NSApp activateIgnoringOtherApps:YES];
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
    return !_writing;
}
- (NSApplicationTerminateReply)applicationShouldTerminate:(NSApplication *)app {
    return _writing ? NSTerminateCancel : NSTerminateNow;
}
- (BOOL)applicationShouldTerminateAfterLastWindowClosed:(NSApplication *)app {
    return YES;
}
- (void)applicationWillTerminate:(NSNotification *)note {
    _quitting = YES;
    [self monitor:@""];
    if (_engine.running) {
        [self push:@"C"];
        [_input closeFile];
    }
}
@end
int main(int argc, const char *argv[]) {
    @autoreleasepool {
        Stage *stage = [Stage new];
        [NSApplication sharedApplication];
        [NSApp
            setActivationPolicy:[NSProcessInfo.processInfo.arguments containsObject:@"--self-test"]
                                    ? NSApplicationActivationPolicyAccessory
                                    : NSApplicationActivationPolicyRegular];
        NSApp.delegate = stage;
        [NSApp run];
    }
    return 0;
}
