#include "effect.h"
#include "file.h"
#include "graphics.h"
#include "introduction.h"
#include "memory.h"
#include "menu.h"
#include "pad.h"
#include "screen_effect.h"
#include "sequence.h"

int sprintf(char *destination, const char *format, ...);
void *memset(void *destination, int value, unsigned int size);

short RunIntroduction(void)
{
    char path[80];
    short columns[16];
    short i, shade, fade = 256;
    int track, result = SEQUENCE_RESULT_FINISHED;
    int buttons, previous;
    unsigned long *file;
    GsSPRITE *sprite, *subtitle;
    GsBG *background;

    file = LoadFile(IntroductionTitlePath);
    sprite = CreateSprite(LoadTimImage(file));
    vfree(file);
    file = LoadFile(IntroductionSubtitlePath);
    subtitle = CreateSprite(LoadTimImage(file));
    vfree(file);
    switch ((short)(CurrentResource - 2)) {
    case 0:
        i = 0;
        track = 1;
        break;
    case 1:
        i = 1;
        track = 2;
        break;
    case 2:
        i = 2;
        track = 3;
        break;
    case 6:
        i = 2;
        track = 4;
        break;
    case 7:
        i = 0;
        track = -1;
        break;
    case 8:
        i = 1;
        track = 5;
        break;
    case 9:
        i = 2;
        track = 6;
        break;
    }
    sprite->my = (sprite->h /= 3) >> 1;
    sprite->v += sprite->h * i;
    sprite->h >>= 1;
    subtitle->my = (subtitle->h /= 3) >> 1;
    subtitle->v += subtitle->h * i;

    /* Retail leaves the initial button latch and unhandled resource choices unset. */
    i = 256;
    do {
        previous = buttons;
        buttons = ReadPadPorts();
        if (i > 0) {
            if (buttons == (MENU_BUTTON_SELECT | MENU_BUTTON_START)) {
                result = SEQUENCE_RESULT_ABORT;
                i = -i;
            }
            if (previous == 0 &&
                (buttons == MENU_BUTTON_START || buttons == MENU_BUTTON_CONFIRM)) {
                result = SEQUENCE_RESULT_CONTINUE;
                i = -i;
            }
        }
        sprite->y = -50;
        DrawSprite(sprite, 1);
        DrawSprite(subtitle, 1);
        shade = i < 0 ? -i : i;
        DrawPatternedScreenBlend(shade, SCREEN_BLEND_UNIFORM, 2, 0);
        PresentFrame(0);
        i--;
    } while (i > -256);
    FreeSprite(sprite);
    PresentFrame(0);
    if (result != SEQUENCE_RESULT_FINISHED)
        return result;

    for (i = 0; IntroductionTracks[i].id != 0; i++) {
        if (IntroductionTracks[i].id == track)
            break;
    }
    if (IntroductionTracks[i].id == 0)
        return SEQUENCE_RESULT_CONTINUE;

    sprintf(path, IntroductionBackgroundFormat, GameImageDirectory, CurrentResource);
    file = LoadFile(path);
    background = CreateBackground(LoadTimImage(file));
    vfree(file);
    sprintf(path, IntroductionTextFormat, GameImageDirectory, CurrentResource);
    file = LoadFile(path);
    sprite = CreateSprite(LoadTimImage(file));
    vfree(file);
    sprite->w >>= 4;
    sprite->mx = sprite->w >> 1;
    sprite->attribute |= 0x50000000;
    memset(columns, 0, sizeof(columns));
    LoadXaArchive(IntroductionAudioPath, IntroductionTracks);
    PlayXaTrack(track);
    while (XaPlaybackState != XA_PLAYING)
        VSync(0);
    GameTick = 0;

    for (;;) {
        previous = buttons;
        buttons = ReadPadPorts();
        if (XaPlaybackState == XA_STOPPED ||
            (previous == 0 && (buttons == MENU_BUTTON_START || buttons == MENU_BUTTON_CONFIRM)) ||
            buttons == (MENU_BUTTON_SELECT | MENU_BUTTON_START)) {
            result = buttons == (MENU_BUTTON_SELECT | MENU_BUTTON_START) ?
                     SEQUENCE_RESULT_ABORT : SEQUENCE_RESULT_CONTINUE;
            if (fade >= 0)
                fade = fade == 0 ? -256 : fade - 256;
        }
        for (i = 0; i < 16; i++) {
            if (GameTick == (i + 1) * 40)
                columns[i] = 1;
            else if (columns[i] != 0) {
                sprite->u = (15 - i) * 16;
                sprite->x = columns[i] - 160;
                shade = sprite->x < 0 ? -sprite->x : sprite->x;
                shade -= 128;
                if (shade <= 0)
                    sprite->r = sprite->g = sprite->b = 128;
                else
                    sprite->r = sprite->g = sprite->b = 128 - (shade << 2);
                DrawSprite(sprite, 1);
                columns[i]++;
                if (columns[i] > 320)
                    columns[i] = 0;
            }
        }
        DrawBackground(background, 2);
        if (fade > 0) {
            fade -= 4;
            DrawPatternedScreenBlend(fade, SCREEN_BLEND_UNIFORM, 2, 0);
        } else if (fade < 0) {
            fade += 4;
            DrawPatternedScreenBlend(fade + 256, SCREEN_BLEND_UNIFORM, 2, 0);
            if (fade >= 0)
                break;
        }
        PresentFrame(4);
    }
    PresentFrame(0);
    StopXaTrack();
    FreeSprite(sprite);
    FreeSprite(subtitle);
    FreeBackground(background);
    return result;
}
