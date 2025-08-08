#pragma once
#import <Cocoa/Cocoa.h>

namespace AurielAI {

class MainWindow {
public:
    MainWindow();
    ~MainWindow();

    bool Create();
    void Show();

private:
    NSWindow* m_window;
    NSWindowController* m_windowController;
};

} // namespace AurielAI