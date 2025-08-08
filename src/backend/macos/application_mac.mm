#import <Cocoa/Cocoa.h>
#include "../core/application.h"
#include "main_window_mac.h"

namespace AurielAI {

Application::Application() {
}

Application::~Application() {
}

int Application::Run() {
    m_mainWindow = std::make_unique<MainWindow>();
    
    if (!m_mainWindow->Create()) {
        return -1;
    }
    
    m_mainWindow->Show();
    
    [NSApp run];
    
    return 0;
}

} // namespace AurielAI