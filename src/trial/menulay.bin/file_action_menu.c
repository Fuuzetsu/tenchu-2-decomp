#include "trial_menu_overlay.h"
#include "menu_card.h"
#include "audio.h"
#include "pad.h"

int UpdateTrialFileActionMenu(void)
{
    char *choices[4] = {
        MenuCardChoices[3], MenuCardChoices[4], MenuCardChoices[6], MenuCardChoices[7]
    };
    int result = TRIAL_FILE_ACTION_NONE;
    int i;
    GsSPRITE *sprite;

    if (!TrialMenuFileActionInputDisabled) {
        if (TrialMenuPressedInput & MENU_BUTTON_CANCEL) {
            PlaySoundEffect(MENU_SOUND_CANCEL, 127);
            result = TRIAL_FILE_ACTION_CANCEL;
        } else if (TrialMenuPressedInput & MENU_BUTTON_CONFIRM) {
            if (TrialMenuFileActionSelection == 3)
                PlaySoundEffect(MENU_SOUND_CANCEL, 127);
            else
                PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
            switch (TrialMenuFileActionSelection) {
            case 0: result = TRIAL_FILE_ACTION_EDIT; break;
            case 1: result = TRIAL_FILE_ACTION_DELETE; break;
            case 2: result = TRIAL_FILE_ACTION_COPY; break;
            case 3: result = TRIAL_FILE_ACTION_CANCEL; break;
            }
            TrialMenuFileActionSelection = 0;
        } else if (TrialMenuPressedInput & PAD_UP) {
            PlaySoundEffect(MENU_SOUND_CURSOR_ALT, 127);
            TrialMenuFileActionSelection = (TrialMenuFileActionSelection + 3) % 4;
        } else if (TrialMenuPressedInput & PAD_DOWN) {
            PlaySoundEffect(MENU_SOUND_CURSOR_ALT, 127);
            TrialMenuFileActionSelection = (TrialMenuFileActionSelection + 1) % 4;
        }
    }
    MenuFontSprite->r = 96;
    MenuFontSprite->g = 0;
    MenuFontSprite->b = 0;
    DrawCenteredTrialMenuText(choices[TrialMenuFileActionSelection], 80,
                             TrialMenuFileActionSelection * 20 - 50, -1);
    MenuFontSprite->r = 0;
    MenuFontSprite->g = 0;
    MenuFontSprite->b = 0;
    for (i = 0; i < 4; i++)
        DrawCenteredTrialMenuText(choices[i], 80, i * 20 - 50, -1);
    MenuFontSprite->r = 128;
    MenuFontSprite->g = 128;
    MenuFontSprite->b = 128;
    sprite = GetTrialMenuSprite(12);
    sprite->x = 80;
    sprite->y = -25;
    sprite->scalex = 4096;
    DrawSprite(sprite, 1);
    return result;
}
