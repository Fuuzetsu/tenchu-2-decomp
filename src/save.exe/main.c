#include "audio.h"
#include "executable.h"
#include "file.h"
#include "menu.h"
#include "pad.h"
#include "save_menu.h"
#include "save_state.h"

int main(void)
{
    RECT font_regions[2] = {{896, 0, 128, 128}, {896, 128, 128, 128}};
    int frame;

    ResetCallback();
    InitFileSystem(1);
    InitGraphicsSystem();
    InitMenuMemoryCard();
    InitPadControl();
    InitAudioSystem();
    SelectMenuFont(1);
    DrawMenuButtonPrompts(MENU_PROMPT_PRELOAD, MENU_PROMPT_NONE, MENU_PROMPT_NONE);
    LoadMenuSound(0, 0);
    SetMenuFontRegions(font_regions);
    for (;;) {
        MenuPreviousInput = MenuInput;
        MenuInput = ReadPadPorts();
        if (UpdateSaveScreen())
            break;
        PresentFrame(0);
    }
    for (frame = 0; frame < 60; frame++)
        PresentFrame(0);
    ClearSaveScreen();
    if (SaveState->game_flags & GAME_FLAG_RETURN_TO_MENU)
        LaunchExecutable(MenuExecutablePath, 0);
    else
        LaunchExecutable(GameExecutablePath, 0);
}
