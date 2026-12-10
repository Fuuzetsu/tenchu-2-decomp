#include "audio.h"
#include "menu.h"
#include "pad.h"
#include "save_state.h"

/* Preview requests still pass through the saved vibration-disable gate.
 * The exit pulse uses the saved byte after confirmation or cancellation. */
void RunVibrationMenu(void)
{
    int previous;

    MenuSelection = SaveState->vibration_disabled;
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
            else if (MenuInput == MENU_BUTTON_CANCEL)
                MenuFade = -8;
            else if (MenuInput == MENU_BUTTON_CONFIRM) {
                MenuFade = -8;
                SaveState->vibration_disabled = MenuSelection;
            }
            if (previous != MenuSelection) {
                if (MenuSelection == 0)
                    SetPadVibration(0, 1, 200, 5);
                PlaySoundEffect(MENU_SOUND_CURSOR, 127);
            }
            if (MenuFade != 0) {
                PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
                if (SaveState->vibration_disabled == 0)
                    SetPadVibration(0, 1, 255, 10);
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
        VibrationImageLayout[2].y = VibrationImageLayout[MenuSelection].y;
        DrawMenuImageLayout(VibrationImageLayout);
        DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_CONFIRM, MENU_PROMPT_CROSS_CANCEL,
                              MENU_PROMPT_NONE);
        PresentFrame(0);
    }
    ClearMenuScreen(0);
}
