#pragma once
#include <windows.h>

namespace AurielAI {

class MainWindow {
public:
    MainWindow(HINSTANCE hInstance);
    ~MainWindow();

    bool Create();
    void Show(int nCmdShow);

private:
    static LRESULT CALLBACK WindowProc(HWND hwnd, UINT uMsg, WPARAM wParam, LPARAM lParam);
    LRESULT HandleMessage(UINT uMsg, WPARAM wParam, LPARAM lParam);

    void RegisterWindowClass();

    HINSTANCE m_hInstance;
    HWND m_hwnd;
    static constexpr const wchar_t* CLASS_NAME = L"AurielAIMainWindow";
};

} // namespace AurielAI