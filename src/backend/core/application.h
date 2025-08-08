#pragma once
#include <memory>

#ifdef _WIN32
#include <windows.h>
#endif

namespace AurielAI {

class MainWindow;

class Application {
public:
#ifdef _WIN32
    Application(HINSTANCE hInstance, int nCmdShow);
#else
    Application();
#endif
    ~Application();

    int Run();

private:
#ifdef _WIN32
    HINSTANCE m_hInstance;
    int m_nCmdShow;
#endif
    std::unique_ptr<MainWindow> m_mainWindow;
};

} // namespace AurielAI