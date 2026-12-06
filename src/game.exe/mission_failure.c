#include "audio.h"
#include "effect.h"
#include "file.h"
#include "memory.h"
#include "menu.h"
#include "mission.h"
#include "save_state.h"
#include "screen_effect.h"

int sprintf(char *destination, const char *format, ...);

short RunMissionFailure(void)
{
    char path[40];
    int buttons = 0, previous;
    int fade = 256, result = SEQUENCE_RESULT_FINISHED;
    int suffix;
    unsigned long *file;
    GsBG *background;

    LoadMissionSound(SOUND_BANK_MENU_CHARACTER, -1);
    suffix = MissionPackPrefixes[CurrentCharacter];
    BackgroundRed = BackgroundGreen = BackgroundBlue = 0;
    sprintf(path, MissionFailureImageFormat, GameImageDirectory, suffix);
    file = LoadFile(path);
    background = CreateBackground(LoadTimImage(file));
    vfree(file);
    LoadXaArchive(MissionMusicPath, MissionMusicTracks);
    PlayXaTrack(4);
    GameTick = 0;

    for (;;) {
        previous = buttons;
        buttons = ReadPadPorts();
        if (result == SEQUENCE_RESULT_FINISHED &&
            SaveState->idle_timeout_seconds * MISSION_TICKS_PER_SECOND < GameTick) {
            result = SEQUENCE_RESULT_ABORT;
            fade = -256;
        }
        if (previous == 0 && result == SEQUENCE_RESULT_FINISHED && fade == 0) {
            if (buttons == MENU_BUTTON_CONFIRM)
                result = SEQUENCE_RESULT_RETRY;
            else if (buttons == MENU_BUTTON_START)
                result = SEQUENCE_RESULT_RETURN_TO_MENU;
            else if (buttons == (MENU_BUTTON_SELECT | MENU_BUTTON_START))
                result = SEQUENCE_RESULT_ABORT;
            if (result != SEQUENCE_RESULT_FINISHED) {
                PlaySoundEffect(2, 127);
                fade = fade == 0 ? -256 : fade - 256;
            }
        }
        if (fade > 0) {
            fade -= 4;
            DrawPatternedScreenBlend(fade, SCREEN_BLEND_UNIFORM, 2, 0);
        } else if (fade < 0) {
            fade += 4;
            DrawPatternedScreenBlend(fade + 256, SCREEN_BLEND_UNIFORM, 2, 0);
            if (fade >= 0)
                break;
        }
        DrawBackground(background, 0);
        PresentFrame(2);
    }

    FreeBackground(background);
    PresentFrame(0);
    StopXaTrack();
    LoadMissionSound(SOUND_BANK_UNLOAD, -1);
    return result;
}
