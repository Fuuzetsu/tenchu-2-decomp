#include "trial_menu_overlay.h"
#include "menu_card.h"
#include "audio.h"
#include "pad.h"

/* Returns card port + 1, three for cancel, or zero while choosing. */
int UpdateTrialCopyPortMenu(void)
{
    char *choices[3] = {
        TrialMenuCardMessages[0], TrialMenuCardMessages[1], MenuCardChoices[7]
    };
    char *heading = TrialMenuCardMessages[2];
    int result = 0;
    int i;
    GsSPRITE *sprite;

    if (!TrialMenuCopyPortInputDisabled) {
        if (TrialMenuPressedInput & MENU_BUTTON_CANCEL) {
            PlaySoundEffect(3, 127);
            result = 3;
        } else if (TrialMenuPressedInput & MENU_BUTTON_CONFIRM) {
            if (TrialMenuCopyPortSelection == 2)
                PlaySoundEffect(3, 127);
            else
                PlaySoundEffect(2, 127);
            switch (TrialMenuCopyPortSelection) {
            case 0: result = 1; break;
            case 1: result = 2; break;
            default: result = 3; break;
            }
        } else if (TrialMenuPressedInput & PAD_UP) {
            PlaySoundEffect(5, 127);
            TrialMenuCopyPortSelection = (TrialMenuCopyPortSelection + 2) % 3;
        } else if (TrialMenuPressedInput & PAD_DOWN) {
            PlaySoundEffect(5, 127);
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
