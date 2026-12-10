#include "trial_menu.h"
#include "menu_card.h"
#include "audio.h"
#include "pad.h"

static inline void SetFormatTextColor(int red, int green, int blue)
{
    MenuFontSprite->r = red;
    MenuFontSprite->g = green;
    MenuFontSprite->b = blue;
}

static inline void DrawUnformattedCardNotice(char **messages, char *text)
{
    DrawCenteredTrialMenuText(text, 0, -30, -1);
    DrawCenteredTrialMenuText(messages[TRIAL_CARD_MESSAGE_UNFORMATTED_DETAIL],
                             0, -10, -1);
}

int UpdateTrialCardFormat(int copy_destination)
{
    char *choices[2] = {MenuCardChoices[MENU_CARD_YES], MenuCardChoices[MENU_CARD_NO]};
    char **messages = TrialMenuCardMessages;
    char *question = messages[TRIAL_CARD_MESSAGE_FORMAT_PROMPT];
    GsSPRITE *sprite;
    int result = TRIAL_DIALOG_PENDING, selection;

    TrialMenuRepeatTicks = 0;
    if (MenuCardFlags[MenuCardPort] &
        (MENU_CARD_MISSING | MENU_CARD_IGNORE_UNFORMATTED)) {
        TrialMenuFormatPhase = TRIAL_FORMAT_UNFORMATTED_NOTICE;
        TrialMenuConfirmationChoice = MENU_CARD_NO;
        PollTrialConfirmation(-1);
        return TRIAL_DIALOG_DECLINE;
    }
    SetFormatTextColor(0, 0, 0);
    if (TrialMenuFormatPhase == TRIAL_FORMAT_ASK) {
        if (TrialMenuPressedInput & MENU_BUTTON_CANCEL) {
            PlaySoundEffect(MENU_SOUND_CANCEL, 127);
            result = TRIAL_DIALOG_DECLINE;
            TrialMenuConfirmationChoice = MENU_CARD_NO;
            MenuCardFlags[MenuCardLastPort] &=
                ~(MENU_CARD_CHECK_AGAIN | MENU_CARD_ACCEPT_PENDING);
            MenuCardFlags[MenuCardPort] |= MENU_CARD_IGNORE_UNFORMATTED;
            TrialMenuFormatPhase = TRIAL_FORMAT_UNFORMATTED_NOTICE;
        } else if (TrialMenuPressedInput & MENU_BUTTON_CONFIRM) {
            if (TrialMenuConfirmationChoice != MENU_CARD_YES) {
                PlaySoundEffect(MENU_SOUND_CANCEL, 127);
                result = TRIAL_DIALOG_DECLINE;
                MenuCardFlags[MenuCardLastPort] &=
                    ~(MENU_CARD_CHECK_AGAIN | MENU_CARD_ACCEPT_PENDING);
                MenuCardFlags[MenuCardPort] |= MENU_CARD_IGNORE_UNFORMATTED;
                TrialMenuFormatPhase = TRIAL_FORMAT_UNFORMATTED_NOTICE;
            } else {
                PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
                TrialMenuFormatPhase = TRIAL_FORMAT_CONFIRM;
            }
            TrialMenuConfirmationChoice = MENU_CARD_NO;
        } else if (TrialMenuPressedInput & (PAD_UP | PAD_DOWN)) {
            PlaySoundEffect(MENU_SOUND_CURSOR_ALT, 127);
            TrialMenuConfirmationChoice ^= 1;
        }
        SetFormatTextColor(0, 0, 0);
        DrawCenteredTrialMenuText(question, 0, -35, -1);
        SetFormatTextColor(96, 0, 0);
        DrawCenteredTrialMenuText(choices[TrialMenuConfirmationChoice], 0,
                                 TrialMenuConfirmationChoice * 14 - 18, -1);
        SetFormatTextColor(0, 0, 0);
        for (selection = 0; selection < 2; selection++)
            DrawCenteredTrialMenuText(choices[selection], 0, selection * 14 - 18, -1);
        SetFormatTextColor(128, 128, 128);
        DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_CONFIRM, MENU_PROMPT_CROSS_CANCEL,
                              MENU_PROMPT_NONE);
    } else if (TrialMenuFormatPhase == TRIAL_FORMAT_CONFIRM) {
        selection = PollTrialConfirmation(0);
        if (selection == TRIAL_DIALOG_ACCEPT)
            TrialMenuFormatPhase = TRIAL_FORMAT_WAIT_FIRST;
        else if (selection == TRIAL_DIALOG_DECLINE)
            TrialMenuFormatPhase = TRIAL_FORMAT_ASK;
        return result;
    } else if (TrialMenuFormatPhase == TRIAL_FORMAT_WAIT_FIRST ||
               TrialMenuFormatPhase == TRIAL_FORMAT_WAIT_SECOND) {
        DrawCenteredTrialMenuText(messages[TRIAL_CARD_MESSAGE_FORMATTING],
                                 0, -30, -1);
        DrawCenteredTrialMenuText(messages[TRIAL_CARD_MESSAGE_KEEP_INSERTED],
                                 0, -10, -1);
        TrialMenuFormatPhase++;
    } else if (TrialMenuFormatPhase == TRIAL_FORMAT_EXECUTE) {
        DrawCenteredTrialMenuText(messages[TRIAL_CARD_MESSAGE_FORMATTING],
                                 0, -30, -1);
        DrawCenteredTrialMenuText(messages[TRIAL_CARD_MESSAGE_KEEP_INSERTED],
                                 0, -10, -1);
        SyncMenuMemoryCard(0);
        if (MemCardFormat(MenuCardPort << 4) == 0)
            TrialMenuFormatPhase = TRIAL_FORMAT_COMPLETE;
        else
            TrialMenuFormatPhase = TRIAL_FORMAT_FAILED;
    } else if (TrialMenuFormatPhase == TRIAL_FORMAT_COMPLETE) {
        DrawCenteredTrialMenuText(messages[TRIAL_CARD_MESSAGE_FORMAT_COMPLETE],
                                 0, -20, -1);
        DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_ACKNOWLEDGE, MENU_PROMPT_NONE, MENU_PROMPT_NONE);
        if (TrialMenuPressedInput & MENU_BUTTON_CONFIRM) {
            PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
            TrialMenuConfirmationChoice = MENU_CARD_NO;
            TrialMenuFormatPhase = TRIAL_FORMAT_UNFORMATTED_NOTICE;
            result = TRIAL_DIALOG_ACCEPT;
        }
    } else if (TrialMenuFormatPhase == TRIAL_FORMAT_FAILED) {
        DrawCenteredTrialMenuText(messages[TRIAL_CARD_MESSAGE_FORMAT_FAILED],
                                 0, -20, -1);
        DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_ACKNOWLEDGE, MENU_PROMPT_NONE, MENU_PROMPT_NONE);
        if (TrialMenuPressedInput & MENU_BUTTON_CONFIRM) {
            PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
            TrialMenuConfirmationChoice = MENU_CARD_NO;
            TrialMenuFormatPhase = TRIAL_FORMAT_UNFORMATTED_NOTICE;
            result = TRIAL_DIALOG_ACCEPT;
        }
    } else if (TrialMenuFormatPhase == TRIAL_FORMAT_UNFORMATTED_NOTICE) {
        if (copy_destination)
            DrawUnformattedCardNotice(messages,
                                      messages[TRIAL_CARD_MESSAGE_COPY_DESTINATION]);
        else
            DrawUnformattedCardNotice(messages,
                                      messages[TRIAL_CARD_MESSAGE_UNFORMATTED]);
        DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_ACKNOWLEDGE, MENU_PROMPT_NONE, MENU_PROMPT_NONE);
        if (TrialMenuPressedInput & MENU_BUTTON_CONFIRM) {
            PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
            TrialMenuFormatPhase = TRIAL_FORMAT_ASK;
        }
    }
    sprite = GetTrialMenuSprite(13);
    sprite->x = 0;
    sprite->y = -25;
    sprite->scalex = 0x1500;
    DrawSprite(sprite, 1);
    return result;
}
