// Build against the shipping window delegate in a throwaway copy of the bundle.
#define main TidyStageMain
#import "../desktop/mac/TidyStage.m"
#undef main

@interface Probe : Stage
@property BOOL checked;
@end
@implementation Probe
- (void)receiveData:(NSData *)data {
    [super receiveData:data];
    if (self.checked || !self.loaded || self.watched.count != 2)
        return;
    self.checked = YES;
    if (self.win.visible || !self.events || !self.status.menu)
        exit(2);
    [self show:nil];
    [self.win performClose:nil];
    if (self.win.visible || !self.engine.running || !self.events)
        exit(3);
    fprintf(stderr, "Background probe ready\n");
    fflush(stderr);
}
- (void)applicationDidFinishLaunching:(NSNotification *)note {
    [super applicationDidFinishLaunching:note];
    dispatch_after(dispatch_time(DISPATCH_TIME_NOW, 25 * NSEC_PER_SEC), dispatch_get_main_queue(),
                   ^{
                     exit(4);
                   });
    dispatch_async(dispatch_get_global_queue(0, 0), ^{
      if (getchar() == 'q')
          dispatch_async(dispatch_get_main_queue(), ^{
            [self show:nil];
            if (!self.win.visible)
                exit(5);
            [NSApp terminate:nil];
          });
    });
}
@end
int main(void) {
    @autoreleasepool {
        Probe *probe = [Probe new];
        [NSApplication sharedApplication];
        [NSApp setActivationPolicy:NSApplicationActivationPolicyAccessory];
        NSApp.delegate = probe;
        [NSApp run];
    }
    return 0;
}
