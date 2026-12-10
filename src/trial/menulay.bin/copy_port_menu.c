#include "trial_menu_overlay.h"
#include "menu_card.h"
#include "audio.h"
#include "pad.h"

/* Destination results retain the original card-port-plus-one encoding. */
int UpdateTrialCopyPortMenu(void)
{
    char *choices[3] = {
        TrialMenuCardMessages[0], TrialMenuCardMessages[1], MenuCardChoices[7]
    };
    char *heading = TrialMenuCardMessages[2];
    int result = TRIAL_COPY_PORT_PENDING;
    int i;
    GsSPRITE *sprite;

    if (!TrialMenuCopyPortInputDisabled) {
        if (TrialMenuPressedInput & MENU_BUTTON_CANCEL) {
            PlaySoundEffect(MENU_SOUND_CANCEL, 127);
            result = TRIAL_COPY_PORT_CANCEL;
        } else if (TrialMenuPressedInput & MENU_BUTTON_CONFIRM) {
            if (TrialMenuCopyPortSelection == 2)
                PlaySoundEffect(MENU_SOUND_CANCEL, 127);
            else
                PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
            switch (TrialMenuCopyPortSelection) {
            case 0: result = TRIAL_COPY_PORT_1; break;
            case 1: result = TRIAL_COPY_PORT_2; break;
            default: result = TRIAL_COPY_PORT_CANCEL; break;
            }
        } else if (TrialMenuPressedInput & PAD_UP) {
            PlaySoundEffect(MENU_SOUND_CURSOR_ALT, 127);
            TrialMenuCopyPortSelection = (TrialMenuCopyPortSelection + 2) % 3;
        } else if (TrialMenuPressedInput & PAD_DOWN) {
            PlaySoundEffect(MENU_SOUND_CURSOR_ALT, 127);
            TrialMenuCopyPortSelection = (TrialMenuCopyPortSelection + 1) % 3;
        }
        MenuFontSprite->r = 0;
        MenuFontSprite->g = 0;
        MenuFontSprite->b = 0;
        DrawCenteredTrialMenuText(heading, 80, -50, -1);
        MenuFontSprite->r = 96;
        MenuFontSprite->g = 0;
        MenuFontSprite->b = 0;
        DrawCenteredTrialMenuText(choices[TrialMenuCopyPortSelection], 80,
                                 TrialMenuCopyPortSelection * 20 - 30, -1);
        MenuFontSprite->r = 0;
        MenuFontSprite->g = 0;
        MenuFontSprite->b = 0;
        for (i = 0; i < 3; i++)
            DrawCenteredTrialMenuText(choices[i], 80, i * 20 - 30, -1);
        MenuFontSprite->r = 128;
        MenuFontSprite->g = 128;
        MenuFontSprite->b = 128;
    }
    sprite = GetTrialMenuSprite(12);
    sprite->x = 80;
    sprite->y = -25;
    sprite->scalex = 4096;
    DrawSprite(sprite, 1);
    return result;
}
