#include "trial_menu.h"
#include "menu.h"
#include "pad.h"

int sprintf(char *destination, const char *format, ...);

static inline void DrawCardNoticePanel(void)
{
    GsSPRITE *sprite = GetTrialMenuSprite(13);

    sprite->x = 0;
    sprite->y = -25;
    sprite->scalex = 0x1500;
    DrawSprite(sprite, 1);
}

int DrawTrialCardChecking(int port)
{
    char message[64];

    sprintf(message, TrialMenuCardMessages[TRIAL_CARD_MESSAGE_CHECKING],
            TrialMenuDigitNames[port + 1]);
    DrawCenteredTrialMenuText(message, 0, -35, -1);
    sprintf(message, TrialMenuCardMessages[TRIAL_CARD_MESSAGE_CHECKING_DETAIL],
            TrialMenuDigitNames[port + 1]);
    DrawCenteredTrialMenuText(message, 0, -18, -1);
    DrawCenteredTrialMenuText(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_KEEP_INSERTED],
                             0, -1, -1);
    DrawCardNoticePanel();
    return 0;
}

int DrawTrialCardReading(int port)
{
    if (port >= 0) {
        DrawCenteredTrialMenuText(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_READING],
                                 0, -30, -1);
        DrawCenteredTrialMenuText(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_KEEP_INSERTED],
                                 0, -10, -1);
    } else
        DrawCenteredTrialMenuText(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_READING],
                                 0, -20, -1);
    DrawCardNoticePanel();
    return 0;
}

int DrawTrialCardWriting(int port)
{
    DrawCenteredTrialMenuText(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_WRITING],
                             0, -30, -1);
    DrawCenteredTrialMenuText(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_KEEP_INSERTED],
                             0, -10, -1);
    DrawCardNoticePanel();
    return 0;
}

int DrawTrialCardReadFailure(int port)
{
    DrawCenteredTrialMenuText(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_READ_FAILED],
                             0, -20, -1);
    DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_ACKNOWLEDGE, MENU_PROMPT_NONE, MENU_PROMPT_NONE);
    DrawCardNoticePanel();
    return 0;
}

int DrawTrialCardWriteFailure(int port)
{
    DrawCenteredTrialMenuText(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_WRITE_FAILED],
                             0, -20, -1);
    DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_ACKNOWLEDGE, MENU_PROMPT_NONE, MENU_PROMPT_NONE);
    DrawCardNoticePanel();
    return 0;
}

int DrawTrialCardWriteComplete(int port)
{
    DrawCenteredTrialMenuText(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_WRITE_COMPLETE],
                             0, -20, -1);
    DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_ACKNOWLEDGE, MENU_PROMPT_NONE, MENU_PROMPT_NONE);
    DrawCardNoticePanel();
    return 0;
}

int DrawTrialCardFull(int port)
{
    DrawCenteredTrialMenuText(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_FULL],
                             0, -30, -1);
    DrawCenteredTrialMenuText(TrialMenuCardMessages[TRIAL_CARD_MESSAGE_FULL_DETAIL],
                             0, -10, -1);
    DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_ACKNOWLEDGE, MENU_PROMPT_NONE, MENU_PROMPT_NONE);
    DrawCardNoticePanel();
    return 0;
}

void DrawTrialCardActivity(void)
{
    int i, time, elapsed;
    GsSPRITE *sprite;

    if (TrialMenuCardActivityTicks) {
        time = VSync(-1);
        elapsed = time - TrialMenuCardPreviousVBlank;
        TrialMenuCardPreviousVBlank = time;
        TrialMenuCardActivityTicks += elapsed;
    } else {
        TrialMenuCardActivityTicks = 1;
        TrialMenuCardPreviousVBlank = VSync(-1);
    }
    for (i = 0; i < 4; i++) {
        sprite = SliceMenuSpriteVertical(GetTrialMenuSprite(3), 4, 1);
        sprite->r = sprite->g = sprite->b = 128;
        sprite->x = i * 16 - 24;
        sprite->y = 9;
        if (i == ((TrialMenuCardActivityTicks >> 3) & 3))
            sprite->g = sprite->b = 64;
        DrawSprite(sprite, 1);
    }
}
