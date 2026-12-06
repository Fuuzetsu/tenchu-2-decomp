#include "trial_menu.h"
#include "menu_card.h"

/* A negative mode resets the retained selection without drawing the prompt. */
int PollTrialConfirmation(int mode)
{
    int result;

    if (mode < 0) {
        TrialMenuConfirmationChoice = MENU_CARD_NO;
        return TRIAL_DIALOG_PENDING;
    }
    result = UpdateTrialConfirmation(
        TrialMenuCommonLabels[TRIAL_MENU_LABEL_CONFIRM], 0,
        &TrialMenuConfirmationChoice);
    DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_CONFIRM, MENU_PROMPT_CROSS_CANCEL, MENU_PROMPT_NONE);
    if (result)
        TrialMenuConfirmationChoice = MENU_CARD_NO;
    return result;
}

int UpdateTrialOverwriteConfirmation(void)
{
    int result;

    result = UpdateTrialConfirmation(TrialMenuFileMessages[5],
                                     TrialMenuFileMessages[6],
                                     &TrialMenuConfirmationChoice);
    DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_CONFIRM, MENU_PROMPT_CROSS_CANCEL, MENU_PROMPT_NONE);
    if (result)
        TrialMenuConfirmationChoice = MENU_CARD_NO;
    return result;
}

int UpdateTrialDefaultConfirmation(void)
{
    int result;

    result = UpdateTrialConfirmation(
        TrialMenuCommonLabels[TRIAL_MENU_LABEL_CONFIRM], 0,
        &TrialMenuConfirmationChoice);
    DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_CONFIRM, MENU_PROMPT_CROSS_CANCEL, MENU_PROMPT_NONE);
    if (result)
        TrialMenuConfirmationChoice = MENU_CARD_NO;
    return result;
}
