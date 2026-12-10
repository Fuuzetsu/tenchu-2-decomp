#include "audio.h"
#include "menu.h"
#include "pad.h"
#include "save_state.h"

void RunSoundModeMenu(void)
{
    int previous;

    MenuSelection = SaveState->mono_sound;
    MenuFade = 240;
    for (;;) {
        MenuPreviousInput = MenuInput;
        MenuInput = ReadPadPorts();
        if (MenuPreviousInput == 0 && MenuFade == 0) {
            previous = MenuSelection;
            if (MenuInput == PAD_UP && MenuSelection != 0)
                MenuSelection--;
            else if (MenuInput == PAD_DOWN && MenuSelection != 1)
                MenuSelection++;
            else if (MenuInput == MENU_BUTTON_CONFIRM) {
                MenuFade = -8;
                SaveState->mono_sound = MenuSelection;
            } else if (MenuInput == MENU_BUTTON_CANCEL)
                MenuFade = -8;
            if (previous != MenuSelection)
                PlaySoundEffect(MENU_SOUND_CURSOR, 127);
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
        SoundModeImageLayout[2].y = SoundModeImageLayout[MenuSelection].y;
        DrawMenuImageLayout(SoundModeImageLayout);
        DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_CONFIRM, MENU_PROMPT_CROSS_CANCEL,
                              MENU_PROMPT_NONE);
        PresentFrame(0);
    }
    ClearMenuScreen(0);
}
