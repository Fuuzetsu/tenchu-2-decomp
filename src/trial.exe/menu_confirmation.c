#include "trial_menu.h"
#include "menu_card.h"
#include "audio.h"
#include "pad.h"

static inline void SetConfirmationTextColor(int red, int green, int blue)
{
    MenuFontSprite->r = red;
    MenuFontSprite->g = green;
    MenuFontSprite->b = blue;
}

/* The choices are snapshotted before input and rendering callbacks.
 * Each layout restores the text colour before the common panel draw. */
int UpdateTrialConfirmation(char *message, char *detail, short *choice)
{
    char *choices[2] = {MenuCardChoices[MENU_CARD_YES], MenuCardChoices[MENU_CARD_NO]};
    int i, result = TRIAL_DIALOG_PENDING;
    GsSPRITE *sprite;

    TrialMenuRepeatTicks = 0;
    SetConfirmationTextColor(0, 0, 0);
    if (!TrialMenuConfirmationInputDisabled) {
        if ((TrialMenuPressedInput & MENU_BUTTON_CANCEL) ||
            ((TrialMenuPressedInput & MENU_BUTTON_CONFIRM) && *choice)) {
            PlaySoundEffect(MENU_SOUND_CANCEL, 127);
            result = TRIAL_DIALOG_DECLINE;
        } else if (TrialMenuPressedInput & MENU_BUTTON_CONFIRM) {
            PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
            result = TRIAL_DIALOG_ACCEPT;
        } else if (TrialMenuPressedInput & (PAD_UP | PAD_DOWN)) {
            PlaySoundEffect(MENU_SOUND_CURSOR_ALT, 127);
            *choice ^= 1;
        }
    }
    if (detail) {
        SetConfirmationTextColor(0, 0, 0);
        DrawCenteredTrialMenuText(message, 0, -45, -1);
        DrawCenteredTrialMenuText(detail, 0, -29, -1);
        SetConfirmationTextColor(96, 0, 0);
        DrawCenteredTrialMenuText(choices[*choice], 0, *choice * 14 - 10, -1);
        SetConfirmationTextColor(0, 0, 0);
        for (i = 0; i < 2; i++)
            DrawCenteredTrialMenuText(choices[i], 0, i * 14 - 10, -1);
        SetConfirmationTextColor(128, 128, 128);
    } else {
        SetConfirmationTextColor(0, 0, 0);
        DrawCenteredTrialMenuText(message, 0, -35, -1);
        SetConfirmationTextColor(96, 0, 0);
        DrawCenteredTrialMenuText(choices[*choice], 0, *choice * 14 - 18, -1);
        SetConfirmationTextColor(0, 0, 0);
        for (i = 0; i < 2; i++)
            DrawCenteredTrialMenuText(choices[i], 0, i * 14 - 18, -1);
        SetConfirmationTextColor(128, 128, 128);
    }
    sprite = GetTrialMenuSprite(13);
    sprite->x = 0;
    sprite->y = -25;
    sprite->scalex = 0x1500;
    DrawSprite(sprite, 1);
    return result;
}
