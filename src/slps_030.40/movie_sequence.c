#include "boot.h"
#include "audio.h"
#include "graphics.h"
#include "movie.h"
#include "pad.h"
#include "menu.h"

void RunBootMovie(char *path, int frames)
{
    int frame = -1;
    int buttons, previous;

    SetDispMask(1);
    OpenGameMovie(path, 1);
    SetMasterVolume(127);
    SetGameMovieVolume(127);
    /* The first input comparison retains the caller-held register. */
    do {
        frame = frame < 0 ? 0 : DecodeGameMovieFrame();
        VSync(2);
        PresentFrame(-1);
        previous = buttons;
        buttons = ReadPadPorts();
        if (!previous && (buttons == MENU_BUTTON_START || buttons == MENU_BUTTON_CONFIRM))
            break;
    } while (frame < frames - 3);
    SetGameMovieVolume(0);
    SetMasterVolume(0);
    CloseGameMovie();
    GsInitGraph2(320, 240, 0x34, 1, 0);
    GsInit3D();
    SetMasterVolume(-1);
}
