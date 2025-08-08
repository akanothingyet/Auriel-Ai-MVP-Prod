#include "application.h"
#include "../ui/main_window.h"

namespace AurielAI {

Application::Application(HINSTANCE hInstance, int nCmdShow)
    : m_hInstance(hInstance), m_nCmdShow(nCmdShow) {
}

Application::~Application() {
}

int Application::Run() {
    m_mainWindow = std::make_unique<MainWindow>(m_hInstance);
    
    if (!m_mainWindow->Create()) {
        return -1;
    }
    
    m_mainWindow->Show(m_nCmdShow);
    
    MSG msg = {};
    while (GetMessage(&msg, NULL, 0, 0)) {
        TranslateMessage(&msg);
        DispatchMessage(&msg);
    }
    
    return static_cast<int>(msg.wParam);
}

} // namespace AurielAI