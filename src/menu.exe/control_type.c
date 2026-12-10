#include "audio.h"
#include "menu.h"
#include "pad.h"
#include "save_state.h"

/* The control diagram uses a different image in the single background cache. */
void RunControlTypeMenu(void)
{
    int previous, i;

    FreeBackground(MenuBackground);
    MenuBackground = 0;
    MenuSelection = SaveState->control_type;
    MenuFade = 240;
    for (i = 0; i < 9; i++)
        ControlTypeImageLayout[i + 1].frame = MenuControlButtonFrames[MenuSelection][i];
    for (;;) {
        MenuPreviousInput = MenuInput;
        MenuInput = ReadPadPorts();
        if (MenuPreviousInput == 0 && MenuFade == 0) {
            previous = MenuSelection;
            if (MenuInput == PAD_LEFT)
                MenuSelection = (MenuSelection + 3) % 4;
            else if (MenuInput == PAD_RIGHT)
                MenuSelection = (MenuSelection + 1) % 4;
            else if (MenuInput == MENU_BUTTON_CANCEL)
                MenuFade = -8;
            else if (MenuInput == MENU_BUTTON_CONFIRM) {
                MenuFade = -8;
                SaveState->control_type = MenuSelection;
            }
            if (previous != MenuSelection) {
                PlaySoundEffect(MENU_SOUND_CURSOR, 127);
                for (i = 0; i < 9; i++)
                    ControlTypeImageLayout[i + 1].frame = MenuControlButtonFrames[MenuSelection][i];
            }
            if (MenuFade != 0) {
                PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
                goto fade;
            }
        } else {
fade:
            if (MenuFade > 0)
                MenuFade -= 8;
            else if (MenuFade < 0) {
                MenuFade -= 8;
                if (MenuFade < -240)
                    break;
            }
            if (MenuFade)
                ClearMenuScreen(MenuFade);
        }
        ControlTypeImageLayout[0].frame = MenuSelection;
        DrawMenuImageLayout(ControlTypeImageLayout);
        DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_CONFIRM, MENU_PROMPT_CROSS_CANCEL,
                              MENU_PROMPT_NONE);
        PresentFrame(0);
    }
    ClearMenuScreen(0);
    FreeBackground(MenuBackground);
    MenuBackground = 0;
}
