#include "audio.h"
#include "executable.h"
#include "file.h"
#include "menu.h"
#include "pad.h"

extern int GameTick;

short RunTitleMenu(void)
{
    /* Movie frame index, then the menu activation flag. */
    int selection, buttons, previous, fade, state, i;
    GsSPRITE *sprite;

    TitleImageLayout[3].flags.bits = MENU_IMAGE_SPRITE | MENU_IMAGE_VERTICAL_STRIP;
    SetMenuImageArchive(LoadFile(TitleImageArchivePath));
    TitleImageLayout[3].flags.bits = MENU_IMAGE_END;
    SetDispMask(1);
    selection = MENU_TITLE_MISSIONS;

    if (TitleMovieFlags & TITLE_MOVIE_OPENING) {
        OpenMenuMovie(OpeningMoviePath, 1);
        SetMasterVolume(127);
        SetMenuMovieVolume(-1);
        state = buttons = -1;
        BackgroundRed = BackgroundGreen = BackgroundBlue = 255;
        do {
            state = state < 0 ? 0 : DecodeMenuMovieFrame();
            VSync(2);
            PresentFrame(-1);
            previous = buttons;
            buttons = ReadPadPorts();
        } while ((previous || (buttons != MENU_BUTTON_START &&
                               buttons != MENU_BUTTON_CONFIRM)) && state < 2690);
        SetMenuMovieVolume(0);
        SetMasterVolume(0);
        CloseMenuMovie();
        GsInitGraph2(320, 240, 0x34, 1, 0);
        PresentFrame(0);
        PresentFrame(0);
        SetMasterVolume(-1);
    }

    sprite = GetMenuSprite(2);
    sprite->r = sprite->g = sprite->b = 0;
    sprite = GetMenuSprite(3);
    sprite->r = sprite->g = sprite->b = 0;
    OpenMenuMovie(TitleMoviePath, 0);
    if (TitleMovieFlags & TITLE_MOVIE_INTRO) {
        SetMasterVolume(127);
        SetMenuMovieVolume(-1);
        state = buttons = -1;
        BackgroundRed = BackgroundGreen = BackgroundBlue = 0;
        do {
            state = state < 0 ? 0 : DecodeMenuMovieFrame();
            if (state >= 213)
                DrawMenuImageLayout(TitleImageLayout);
            VSync(2);
            PresentFrame(-1);
            previous = buttons;
            buttons = ReadPadPorts();
        } while ((previous || (buttons != MENU_BUTTON_START &&
                               buttons != MENU_BUTTON_CONFIRM)) && state < 213);
        SetMenuMovieVolume(0);
        SetMasterVolume(0);
        fade = 0;
        CloseMenuMovie();
        SetMasterVolume(-1);
    } else {
        fade = 240;
        CloseMenuMovie();
    }

    state = 0;
    GameTick = 0;
    for (;;) {
        /* Retail leaves buttons uninitialised when neither movie runs. The
         * initial fade prevents that carried register from accepting input. */
        previous = buttons;
        buttons = ReadPadPorts();
        if (fade == 0 && GameTick > 1800) {
            fade = -8;
            selection = MENU_TITLE_TIMEOUT;
        }
        if (previous == 0 && fade == 0) {
            if (buttons) {
                GameTick = 0;
                if (!state) {
                    PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
                    state = -1;
                    buttons = -1;
                }
            }
            if (buttons == PAD_UP && selection > MENU_TITLE_MISSIONS) {
                PlaySoundEffect(MENU_SOUND_CURSOR, 127);
                selection--;
            } else if (buttons == PAD_DOWN && selection < MENU_TITLE_OPTIONS) {
                PlaySoundEffect(MENU_SOUND_CURSOR, 127);
                selection++;
            } else if (buttons == MENU_BUTTON_CONFIRM) {
                PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
                fade = -8;
            }
        }
        if (fade > 0)
            fade -= 8;
        else if (fade < 0) {
            fade -= 8;
            if (fade < -240)
                break;
        }
        if (fade)
            DrawTitleFade(fade);
        sprite = GetMenuSprite(2);
        if ((signed char)sprite->r >= 0) {
            /* Red/green receive the old blue value, including the final
             * signed-byte boundary. Preserve the original postincrement. */
            sprite->r = sprite->g = sprite->b++;
            sprite = GetMenuSprite(3);
            sprite->r = sprite->g = sprite->b++;
        }
        DrawMenuImageLayout(TitleImageLayout);
        for (i = 0; state && i < MENU_TITLE_CHOICE_COUNT; i++) {
            GsSPRITE *sprite;
            sprite = GetMenuSprite(1);
            sprite = SliceMenuSpriteVertical(sprite, MENU_TITLE_CHOICE_COUNT, i);
            sprite->x = TitleImageLayout[i + 3].x;
            sprite->y = TitleImageLayout[i + 3].y;
            if (i != selection) {
                sprite->r = 128;
                sprite->g = sprite->b = 0;
                sprite->attribute |= 0x40000000;
            }
            DrawSprite(sprite, 1);
        }
        PresentFrame(0);
    }
    SetMenuImageArchive(0);
    DrawTitleFade(0);
    GsInit3D();
    if (selection < 0)
        TitleMovieFlags = TITLE_MOVIE_OPENING | TITLE_MOVIE_INTRO;
    else
        TitleMovieFlags = 0;
    return selection;
}
