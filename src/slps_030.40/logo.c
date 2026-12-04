#include "boot.h"
#include "file.h"
#include "graphics.h"
#include "memory.h"
#include "pad.h"
#include "menu.h"

extern int GameTick;

enum BootLogoPhase {
    BOOT_LOGO_FADE_IN,
    BOOT_LOGO_HOLD,
    BOOT_LOGO_FADE_OUT,
    BOOT_LOGO_DONE
};

void ShowBootLogo(void)
{
    void *data;
    GsBG *background;
    int phase = BOOT_LOGO_FADE_IN;
    int buttons, previous;

    data = LoadFile(BootLogoPath);
    background = CreateBackground(LoadTimImage(data));
    background->b = 0;
    vfree(data);
    /* The first input comparison retains the caller-held register. */
    do {
        previous = buttons;
        buttons = ReadPadPorts();
        if (!previous && (buttons == MENU_BUTTON_START || buttons == MENU_BUTTON_CONFIRM))
            break;
        switch (phase) {
        case BOOT_LOGO_FADE_IN:
            background->r = background->g = background->b += 8;
            if ((signed char)background->b < 0) {
                GameTick = 0;
                phase = BOOT_LOGO_HOLD;
            }
            break;
        case BOOT_LOGO_HOLD:
            if (GameTick >= 90)
                phase = BOOT_LOGO_FADE_OUT;
            break;
        case BOOT_LOGO_FADE_OUT:
            background->r = background->g = background->b -= 8;
            if (!background->b)
                phase = BOOT_LOGO_DONE;
            break;
        }
        DrawBackground(background, 1);
        PresentFrame(2);
    } while (phase != BOOT_LOGO_DONE);
    FreeBackground(background);
}
