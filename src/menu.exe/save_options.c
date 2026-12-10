#include "audio.h"
#include "menu.h"
#include "pad.h"
#include "save_state.h"

/* Load/save dialogs suspend the choices and their fade. The toggle is stored
 * immediately; Cancel exits with the most recently selected or loaded value. */
void RunSaveOptionsMenu(void)
{
    int running = 1;
    int save_enabled = SaveState->save_enabled;
    int previous;

    MenuFade = 240;
    MenuSelection = 0;
    SaveOptionsImageLayout[4].frame = 3 - save_enabled;
    SetMenuFontMode(1);
    MenuFontSprite->r = 128;
    MenuFontSprite->g = 128;
    MenuFontSprite->b = 128;
    do {
        MenuPreviousInput = MenuInput;
        MenuInput = ReadPadPorts();
        switch (MenuSaveOptionsMode) {
        case MENU_SAVE_CHOICES:
            if (MenuPreviousInput == 0 && MenuFade == 0) {
                previous = MenuSelection;
                if (MenuInput == PAD_UP && MenuSelection != 0)
                    MenuSelection--;
                else if (MenuInput == PAD_DOWN && MenuSelection != MENU_SAVE_ENABLE)
                    MenuSelection++;
                else if (MenuInput == MENU_BUTTON_CANCEL) {
                    MenuFade = -8;
                    SaveState->save_enabled = save_enabled;
                    PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
                } else if (MenuInput == MENU_BUTTON_CONFIRM) {
                    PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
                    switch (MenuSelection) {
                    case MENU_SAVE_LOAD:
                        MenuCardPort = 0;
                        MenuCardOperation = MENU_CARD_OP_EXIST;
                        MenuSaveOptionsMode = MENU_SAVE_LOADING;
                        MenuCardFlags[0] |= MENU_CARD_CHECK_PENDING;
                        break;
                    case MENU_SAVE_WRITE:
                        MenuCardPort = 0;
                        MenuCardOperation = MENU_CARD_OP_EXIST;
                        MenuSaveOptionsMode = MENU_SAVE_WRITING;
                        MenuCardFlags[0] |= MENU_CARD_CHECK_PENDING;
                        break;
                    case MENU_SAVE_ENABLE:
                        save_enabled = 1 - save_enabled;
                        SaveOptionsImageLayout[4].frame = 3 - save_enabled;
                        SaveState->save_enabled = save_enabled;
                        break;
                    }
                }
                if (previous != MenuSelection)
                    PlaySoundEffect(MENU_SOUND_CURSOR, 127);
            }
            if (MenuFade > 0)
                MenuFade -= 8;
            else if (MenuFade < 0) {
                MenuFade -= 8;
                if (MenuFade < -240)
                    running = 0;
            }
            if (MenuFade)
                ClearMenuScreen(MenuFade);
            SaveOptionsImageLayout[3].y = SaveOptionsImageLayout[MenuSelection].y;
            DrawMenuImageLayout(SaveOptionsImageLayout);
            DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_SELECT, MENU_PROMPT_CROSS_FINISH,
                                  MENU_PROMPT_NONE);
            break;
        case MENU_SAVE_LOADING:
            if (UpdateMenuCardLoad()) {
                MenuSaveOptionsMode = MENU_SAVE_CHOICES;
                save_enabled = SaveState->save_enabled;
                SaveOptionsImageLayout[4].frame = 3 - save_enabled;
                SetSoundEffectVolume(-1);
                SetXaVolume(-1);
            }
            DrawMenuImageLayout(SaveOptionsBackdropLayout);
            break;
        case MENU_SAVE_WRITING:
            if (UpdateMenuCardSave())
                MenuSaveOptionsMode = MENU_SAVE_CHOICES;
            DrawMenuImageLayout(SaveOptionsBackdropLayout);
            break;
        }
        PresentFrame(0);
    } while (running);
    ClearMenuScreen(0);
}
