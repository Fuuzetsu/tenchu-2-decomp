#include "audio.h"
#include "executable.h"
#include "file.h"
#include "graphics.h"
#include "model_draw.h"
#include "pad.h"
#include "trial_menu.h"

int main(void)
{
    /* Retain the font/debug texture columns at the right edge of VRAM. */
    RECT clear_region = {0, 0, 960, 512};

    ResetCallback();
    InitFileSystem(1);
    InitGraphicsSystem();
    InitMenuMemoryCard();
    InitPadControl();
    InitAudioSystem();
    LoadXaArchive(0, 0);
    LoadMissionSound(0, 0);
    ClearImage(&clear_region, 0, 0, 0);
    DrawSync(0);
    BackgroundRed = 0;
    BackgroundGreen = 0;
    BackgroundBlue = 0;
    SetModelColors(MODEL_COLOR_OBJECTS, 0);
    SetModelColors(MODEL_COLOR_WORLD, 0);
    RunTrialSession();
    LaunchExecutable("\\TENCHU2\\MENU.EXE;1", 0);
    /* The original return leaves the executable handoff's result untouched. */
}
