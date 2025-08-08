#include <windows.h>
#include "core/application.h"

int WINAPI WinMain(HINSTANCE hInstance, HINSTANCE hPrevInstance, LPSTR lpCmdLine, int nCmdShow) {
    AurielAI::Application app(hInstance, nCmdShow);
    return app.Run();
}