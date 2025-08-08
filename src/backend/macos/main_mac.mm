#import <Cocoa/Cocoa.h>
#include "../core/application.h"

int main(int argc, const char * argv[]) {
    @autoreleasepool {
        NSApplication *app = [NSApplication sharedApplication];
        
        AurielAI::Application aurielApp;
        return aurielApp.Run();
    }
}