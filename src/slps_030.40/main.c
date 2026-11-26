#include "boot.h"
#include "audio.h"
#include "executable.h"
#include "file.h"
#include "graphics.h"
#include "pad.h"
#include "save_state.h"

int main(void)
{
    ResetCallback();
    VSync(180);
    InitSaveState();
    InitFileSystem(1);
    InitGraphicsSystem();
    InitPadControl();
    InitAudioSystem();
    ClearBootScreen();
    LoadModule(BootMovieModulePath);
    RunBootMovie(BootAcquireMoviePath, 119);
    ClearBootScreen();
    RunBootMovie(BootActivisionMoviePath, 210);
    ClearBootScreen();
    LaunchExecutable(MenuExecutablePath, 0);
    /* Startup does not specify a return value if the executable handoff returns. */
}
