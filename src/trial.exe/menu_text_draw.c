#include "trial_menu.h"
#include "menu.h"

char *strncpy(char *destination, const char *source, unsigned int count);
int sprintf(char *destination, const char *format, ...);

int DrawTrialMenuTextSpan(char *text, short x, short y, short bytes)
{
    char message[64];

    strncpy(message, text, bytes);
    message[bytes] = 0;
    return (short)DrawMenuText(message, x, y);
}

int DrawCenteredTrialMenuText(char *text, short x, short y, short limit)
{
    char message[128];

    if (limit < 0) {
        strncpy(message + 1, text, 126);
        limit = 126;
    } else
        strncpy(message + 1, text, limit);
    message[0] = '_';
    /* TRIAL keeps all copied bytes after the centering prefix. */
    message[limit + 1] = 0;
    return (short)DrawMenuText(message, x, y);
}

int DrawTrialMenuTime(int time, short x, short y, short ticks)
{
    char message[32];

    if (!ticks)
        sprintf(message, TrialMenuSecondsFormat, time / 60, time % 60);
    else
        sprintf(message, TrialMenuTicksFormat, time / 1800,
                time / 30 % 60, time % 30 / 3);
    return (short)DrawMenuText(message, x, y);
}

int DrawTrialMenuNumber(int number, short x, short y)
{
    char message[8];

    sprintf(message, TrialMenuNumberFormat, number);
    return (short)DrawMenuText(message, x, y);
}

char *ExpandTrialMenuAscii(char *text)
{
    char *output = TrialMenuWideTextBuffer;

    for (; *text; text++) {
        unsigned short code = TrialMenuFullWidthCodes[*text];
        *output++ = code >> 8;
        *output++ = code;
    }
    *output = 0;
    return TrialMenuWideTextBuffer;
}
