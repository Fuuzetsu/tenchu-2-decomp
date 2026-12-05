#include "audio.h"
#include "effect.h"
#include "file.h"
#include "memory.h"
#include "mission.h"
#include "save_state.h"
#include "screen_effect.h"

int sprintf(char *destination, const char *format, ...);

short RunMissionFailure(void)
{
    char path[40];
    int buttons = 0, previous;
    int fade = 256, result = 0;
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
        if (result == 0 && SaveState->idle_timeout_seconds * 30 < GameTick) {
            result = -3;
            fade = -256;
        }
        if (previous == 0 && result == 0 && fade == 0) {
            if (buttons == 0x2000)
                result = -1;
            else if (buttons == 8)
                result = -2;
            else if (buttons == 9)
                result = -3;
            if (result != 0) {
                PlaySoundEffect(2, 127);
                fade = fade == 0 ? -256 : fade - 256;
            }
        }
        if (fade > 0) {
            fade -= 4;
            DrawPatternedScreenBlend(fade, 0, 2, 0);
        } else if (fade < 0) {
            fade += 4;
            DrawPatternedScreenBlend(fade + 256, 0, 2, 0);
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
