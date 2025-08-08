#import <Cocoa/Cocoa.h>
#include "main_window_mac.h"

@interface AurielWindowController : NSWindowController <NSWindowDelegate>
@end

@implementation AurielWindowController

- (void)windowDidLoad {
    [super windowDidLoad];
}

- (void)windowWillClose:(NSNotification *)notification {
    [NSApp terminate:nil];
}

@end

namespace AurielAI {

MainWindow::MainWindow() : m_window(nil), m_windowController(nil) {
}

MainWindow::~MainWindow() {
    if (m_window) {
        [m_window release];
    }
    if (m_windowController) {
        [m_windowController release];
    }
}

bool MainWindow::Create() {
    NSRect frame = NSMakeRect(0, 0, 800, 600);
    NSUInteger styleMask = NSWindowStyleMaskTitled | NSWindowStyleMaskClosable | 
                           NSWindowStyleMaskMiniaturizable | NSWindowStyleMaskResizable;
    
    m_window = [[NSWindow alloc] initWithContentRect:frame
                                           styleMask:styleMask
                                             backing:NSBackingStoreBuffered
                                               defer:NO];
    
    [m_window setTitle:@"Auriel AI - Virtual Assistant"];
    [m_window center];
    
    // Create a simple text view for now
    NSTextView *textView = [[NSTextView alloc] initWithFrame:frame];
    [textView setString:@"Auriel AI - Virtual Assistant\n\nWelcome to Auriel AI!"];
    [textView setAlignment:NSTextAlignmentCenter];
    [textView setEditable:NO];
    
    [m_window setContentView:textView];
    [textView release];
    
    m_windowController = [[AurielWindowController alloc] initWithWindow:m_window];
    [m_window setDelegate:(id<NSWindowDelegate>)m_windowController];
    
    return true;
}

void MainWindow::Show() {
    [m_window makeKeyAndOrderFront:nil];
    [NSApp activateIgnoringOtherApps:YES];
}

} // namespace AurielAI