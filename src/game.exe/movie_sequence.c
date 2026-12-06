#include "audio.h"
#include "file.h"
#include "graphics.h"
#include "map_model.h"
#include "movie.h"
#include "menu.h"
#include "pad.h"
#include "sequence.h"

int sprintf(char *destination, const char *format, ...);

short RunMovieSequence(void)
{
    RECT rectangle;
    char path[256];
    int frame = -1, result = SEQUENCE_RESULT_FINISHED;
    int buttons, previous;

    if (GameMovieFrameCounts[CurrentResource] == 0)
        return SEQUENCE_RESULT_CONTINUE;
    LoadModule(GameMovieModulePath);
    SetDispMask(1);
    sprintf(path, GameMoviePathFormat, CurrentResource);
    OpenGameMovie(path, 1);
    BackgroundRed = BackgroundGreen = BackgroundBlue = 0;
    SetGameMovieVolume(-1);
    SetMasterVolume(127);

    /* Retail first tests the caller-held input register. */
    do {
        frame = frame < 0 ? 0 : DecodeGameMovieFrame();
        VSync(2);
        PresentFrame(-1);
        previous = buttons;
        buttons = ReadPadPorts();
        if (previous == 0 && (buttons == MENU_BUTTON_START || buttons == MENU_BUTTON_CONFIRM))
            result = SEQUENCE_RESULT_CONTINUE;
        else if (buttons == (MENU_BUTTON_SELECT | MENU_BUTTON_START))
            result = SEQUENCE_RESULT_ABORT;
        if (result != SEQUENCE_RESULT_FINISHED)
            break;
    } while (frame < GameMovieFrameCounts[CurrentResource] - 3);
    if (result == SEQUENCE_RESULT_FINISHED)
        result = SEQUENCE_RESULT_CONTINUE;

    SetGameMovieVolume(0);
    SetMasterVolume(0);
    CloseGameMovie();
    GsInitGraph2(320, 240, 0x34, 1, 0);
    GsInit3D();
    InitMapModelStorage();
    rectangle.w = 320;
    rectangle.x = 0;
    rectangle.y = 0;
    rectangle.h = 480;
    BackgroundRed = 0;
    BackgroundGreen = 0;
    BackgroundBlue = 0;
    ClearImage(&rectangle, 0, 0, 0);
    PresentFrame(0);
    return result;
}
