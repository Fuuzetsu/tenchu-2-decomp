#include "audio.h"
#include "executable.h"
#include "file.h"
#include "menu.h"
#include "pad.h"
#include "save_state.h"

int main(void)
{
    RECT font_regions[2] = {{896, 0, 128, 128}, {896, 128, 128, 128}};
    int selection;

    ResetCallback();
    InitFileSystem(1);
    InitGraphicsSystem();
    ClearMenuScreen(MENU_FADE_CLEAR_VRAM);
    InitMenuMemoryCard();
    InitPadControl();
    InitAudioSystem();
    LoadXaArchive(0, 0);
    LoadModule(MenuMovieModulePath);
    LoadMenuSound(0, 0);
    SetMenuFontRegions(font_regions);
    if (!(SaveState->game_flags & GAME_FLAG_MENU_INITIALIZED)) {
        SelectMenuFont(1);
        while (!PollStartupMemoryCard()) {
            ReadPadPorts();
            PresentFrame(2);
        }
        TitleMovieFlags = TITLE_MOVIE_OPENING | TITLE_MOVIE_INTRO;
        SaveState->game_flags |= GAME_FLAG_MENU_INITIALIZED;
    } else
        TitleMovieFlags = TITLE_MOVIE_INTRO;
    SetSoundEffectVolume(-1);
    SetXaVolume(-1);

    for (;;) {
        selection = RunTitleMenu();
        if (selection == MENU_TITLE_TIMEOUT)
            continue;
        switch (selection) {
        case MENU_TITLE_MISSIONS:
            RunMissionMenu();
            break;
        case MENU_TITLE_TRIAL:
            LaunchExecutable(TrialExecutablePath, 0);
            break;
        case MENU_TITLE_OPTIONS:
            RunOptionsMenu();
            break;
        }
    }
}
