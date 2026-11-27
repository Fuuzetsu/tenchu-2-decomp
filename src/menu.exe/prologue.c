#include "audio.h"
#include "file.h"
#include "introduction.h"
#include "memory.h"
#include "menu.h"
#include "pad.h"

void RunPrologueScreen(void)
{
    short positions[20], base_u[2];
    short input = -1, previous, fade = 128;
    short i, ticks, panel, inner_width;
    unsigned short color_width;
    GsBG *background;
    GsSPRITE *first_text, *last_text, *sprite;
    void *file;

    file = LoadFile(PrologueBackgroundPath);
    background = CreateBackground(LoadTimImage(file));
    vfree(file);
    file = LoadFile(PrologueTextFirstPath);
    first_text = CreateSprite(LoadTimImage(file));
    vfree(file);
    file = LoadFile(PrologueTextLastPath);
    last_text = CreateSprite(LoadTimImage(file));
    vfree(file);
    first_text->mx = (first_text->w >>= 4) >> 1;
    base_u[0] = first_text->u + first_text->w * 15;
    last_text->mx = (last_text->w >>= 2) >> 1;
    base_u[1] = last_text->u + last_text->w * 3;
    first_text->attribute |= 0x50000000;
    last_text->attribute |= 0x50000000;
    for (i = 0; i < 20; i++)
        positions[i] = -32768;
    LoadXaArchive(MenuNarrationPath, IntroductionTracks);
    PlayXaTrack(117);
    /* The colour width survives the wait; the signed bound is copied afterward. */
    color_width = 128;
    while (XaPlaybackState != XA_PLAYING)
        VSync(0);
    inner_width = color_width;
    ticks = 0;

    for (;;) {
        previous = input;
        input = ReadPadPorts();
        if (fade) {
            if (fade > 0)
                fade -= 8;
            else if (fade < 0) {
                fade -= 8;
                if (fade < -240)
                    break;
            }
            if (fade)
                ClearMenuScreen(fade);
        } else if ((!previous && (input == MENU_BUTTON_START || input == MENU_BUTTON_CONFIRM)) ||
                   XaPlaybackState == XA_STOPPED)
            fade = -8;

        panel = ticks / 30;
        if ((short)(ticks % 30) == 0 && panel < 20)
            positions[panel] = -160;
        for (i = 0; i < 20; i++) {
            if (positions[i] == -32768)
                continue;
            sprite = i < 16 ? first_text : last_text;
            sprite->u = base_u[i < 16 ? 0 : 1] - (short)(i % 16) * sprite->w;
            sprite->x = positions[i];
            /* Bounds use signed X; edge colours use its low byte. */
            if (sprite->x < -inner_width)
                sprite->r = sprite->g = sprite->b =
                    (32 - ((unsigned char)color_width - (unsigned char)sprite->x)) * 4;
            else if (sprite->x > inner_width)
                sprite->r = sprite->g = sprite->b =
                    (32 - ((unsigned char)sprite->x - color_width)) * 4;
            else
                sprite->r = sprite->g = sprite->b = 128;
            DrawSprite(sprite, 1);
            if (++positions[i] >= 160)
                positions[i] = -32768;
        }
        DrawBackground(background, 2);
        PresentFrame(4);
        ticks++;
    }
    PresentFrame(0);
    StopXaTrack();
    FreeSprite(first_text);
    FreeSprite(last_text);
    FreeBackground(background);
}
