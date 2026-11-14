#include "executable.h"
#include "system.h"

void LaunchExecutable(char *name, VSyncHandler callback)
{
    short index;
    EXEC *executable;

    ShowLoadingScreen();
    VSyncCallback(0);
    VSync(10);
    for (index = 0; index < CleanupCallbackCount; index++)
        CleanupCallbacks[index]();
    CdFlush();
    CdInit();
    VSyncCallback(callback);
    index = CdlModeSpeed;
    while (!CdControlB(CdlSetmode, (unsigned char *)&index, 0))
    {
    }
    do
    {
        executable = CdReadExec(name);
    } while (executable == 0);
    StopCallback();
    VSync(10);
    executable->s_addr = 0x801ffff0;
    executable->s_size = 0;
    Exec(executable, 0, 0);
}
