#include "trial_menu_overlay.h"
#include "menu_card.h"
#include "audio.h"
#include "pad.h"

int MemCardDeleteFile(long channel, char *name);

static inline void SetDeleteTextColor(int r, int g, int b)
{
    MenuFontSprite->r = r;
    MenuFontSprite->g = g;
    MenuFontSprite->b = b;
}

static inline void DrawDeletingNotice(void)
{
    DrawCenteredTrialMenuText(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_DELETING],
                             0, -30, -1);
    DrawCenteredTrialMenuText(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_KEEP_INSERTED],
                             0, -10, -1);
}

int UpdateTrialDeleteMenu(void)
{
    char *choices[2] = {MenuCardChoices[MENU_CARD_YES], MenuCardChoices[MENU_CARD_NO]};
    char *heading = TrialMenuFileMessages[1];
    int result = TRIAL_DIALOG_PENDING;
    int choice;
    GsSPRITE *sprite;

    TrialMenuRepeatTicks = 0;
    if (MenuCardFlags[MenuCardPort] & (MENU_CARD_MISSING | MENU_CARD_IGNORE_UNFORMATTED)) {
        TrialMenuDeletePhase = TRIAL_DELETE_ASK;
        PollTrialConfirmation(-1);
        return TRIAL_DIALOG_DECLINE;
    }
    SetDeleteTextColor(0, 0, 0);
    if (TrialMenuDeletePhase == TRIAL_DELETE_ASK) {
        if (TrialMenuPressedInput & MENU_BUTTON_CANCEL) {
            PlaySoundEffect(MENU_SOUND_CANCEL, 127);
            result = TRIAL_DIALOG_DECLINE;
        } else if (TrialMenuPressedInput & MENU_BUTTON_CONFIRM) {
            if (TrialMenuDeleteSelection) {
                PlaySoundEffect(MENU_SOUND_CANCEL, 127);
                result = TRIAL_DIALOG_DECLINE;
            } else {
                TrialMenuDeletePhase = TRIAL_DELETE_CONFIRM;
                PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
            }
            TrialMenuDeleteSelection = MENU_CARD_YES;
        } else if (TrialMenuPressedInput & PAD_UP) {
            PlaySoundEffect(MENU_SOUND_CURSOR_ALT, 127);
            TrialMenuDeleteSelection = MENU_CARD_YES;
        } else if (TrialMenuPressedInput & PAD_DOWN) {
            PlaySoundEffect(MENU_SOUND_CURSOR_ALT, 127);
            TrialMenuDeleteSelection = MENU_CARD_NO;
        }
        SetDeleteTextColor(0, 0, 0);
        DrawCenteredTrialMenuText(heading, 0, -35, -1);
        SetDeleteTextColor(96, 0, 0);
        DrawCenteredTrialMenuText(choices[TrialMenuDeleteSelection], 0,
                                 TrialMenuDeleteSelection * 14 - 18, -1);
        SetDeleteTextColor(0, 0, 0);
        for (choice = 0; choice < 2; choice++)
            DrawCenteredTrialMenuText(choices[choice], 0, choice * 14 - 18, -1);
        SetDeleteTextColor(128, 128, 128);
        DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_CONFIRM, MENU_PROMPT_CROSS_CANCEL,
                              MENU_PROMPT_NONE);
    } else if (TrialMenuDeletePhase == TRIAL_DELETE_CONFIRM) {
        choice = PollTrialConfirmation(0);
        if (choice == TRIAL_DIALOG_ACCEPT)
            TrialMenuDeletePhase = TRIAL_DELETE_WAIT_FIRST;
        else if (choice == TRIAL_DIALOG_DECLINE) {
            result = TRIAL_DIALOG_DECLINE;
            TrialMenuDeletePhase = TRIAL_DELETE_ASK;
            TrialMenuDeleteSelection = MENU_CARD_YES;
        }
        DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_CONFIRM, MENU_PROMPT_CROSS_CANCEL,
                              MENU_PROMPT_NONE);
        return result;
    } else if (TrialMenuDeletePhase == TRIAL_DELETE_WAIT_FIRST ||
               TrialMenuDeletePhase == TRIAL_DELETE_WAIT_SECOND) {
        DrawDeletingNotice();
        TrialMenuDeletePhase++;
    } else if (TrialMenuDeletePhase == TRIAL_DELETE_EXECUTE) {
        DrawDeletingNotice();
        SyncMenuMemoryCard(0);
        if (!MemCardDeleteFile(MenuCardPort << 4, TrialMenuSelectedPath))
            TrialMenuDeletePhase = TRIAL_DELETE_COMPLETE;
        else
            TrialMenuDeletePhase = TRIAL_DELETE_FAILED;
    } else if (TrialMenuDeletePhase == TRIAL_DELETE_COMPLETE) {
        DrawCenteredTrialMenuText(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_DELETE_COMPLETE],
                                 0, -20, -1);
        DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_ACKNOWLEDGE, MENU_PROMPT_NONE, MENU_PROMPT_NONE);
        if (TrialMenuPressedInput & MENU_BUTTON_CONFIRM) {
            PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
            result = TRIAL_DIALOG_ACCEPT;
            TrialMenuDeletePhase = TRIAL_DELETE_ASK;
            TrialMenuDeleteSelection = MENU_CARD_YES;
        }
    } else if (TrialMenuDeletePhase == TRIAL_DELETE_FAILED) {
        DrawCenteredTrialMenuText(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_DELETE_FAILED],
                                 0, -20, -1);
        DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_ACKNOWLEDGE, MENU_PROMPT_NONE, MENU_PROMPT_NONE);
        if (TrialMenuPressedInput & MENU_BUTTON_CONFIRM) {
            PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
            result = TRIAL_DIALOG_DECLINE;
            TrialMenuDeletePhase = TRIAL_DELETE_ASK;
            TrialMenuDeleteSelection = MENU_CARD_YES;
        }
    }
    sprite = GetTrialMenuSprite(13);
    sprite->x = 0;
    sprite->y = -25;
    sprite->scalex = 0x1500;
    DrawSprite(sprite, 1);
    return result;
}
