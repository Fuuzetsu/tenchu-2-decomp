#include "trial_menu_overlay.h"

int sprintf(char *destination, const char *format, ...);

static inline void DrawCopyNoticePanel(void)
{
    GsSPRITE *sprite = GetTrialMenuSprite(13);

    sprite->x = 0;
    sprite->y = -25;
    sprite->scalex = 0x1500;
    DrawSprite(sprite, 1);
}

int DrawTrialCardCopying(int port)
{
    DrawCenteredTrialMenuText(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_COPYING],
                             0, -30, -1);
    DrawCenteredTrialMenuText(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_KEEP_INSERTED],
                             0, -10, -1);
    DrawCopyNoticePanel();
    return 0;
}

int DrawTrialCopyCardMissing(int port)
{
    char message[64];

    sprintf(message, TrialMenuCardMessages[3], TrialMenuDigitNames[port + 1]);
    if (TrialMenuCardMessages[4]) {
        DrawCenteredTrialMenuText(message, 0, -30, -1);
        sprintf(message, TrialMenuCardMessages[4], TrialMenuDigitNames[port + 1]);
        DrawCenteredTrialMenuText(message, 0, -10, -1);
    } else
        DrawCenteredTrialMenuText(message, 0, -20, -1);
    DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_ACKNOWLEDGE, MENU_PROMPT_NONE, MENU_PROMPT_NONE);
    DrawCopyNoticePanel();
    return 0;
}

int DrawTrialCardCopyFailure(int port)
{
    DrawCenteredTrialMenuText(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_COPY_FAILED],
                             0, -20, -1);
    DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_ACKNOWLEDGE, MENU_PROMPT_NONE, MENU_PROMPT_NONE);
    DrawCopyNoticePanel();
    return 0;
}

int DrawTrialCardCopyComplete(int port)
{
    DrawCenteredTrialMenuText(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_COPY_COMPLETE],
                             0, -20, -1);
    DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_ACKNOWLEDGE, MENU_PROMPT_NONE, MENU_PROMPT_NONE);
    DrawCopyNoticePanel();
    return 0;
}
