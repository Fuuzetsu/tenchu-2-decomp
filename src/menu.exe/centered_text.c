#include "menu.h"

char *strncpy(char *destination, const char *source, unsigned int count);

int DrawCenteredMenuText(char *text, short x, short y, short limit)
{
    char message[128];

    if (limit < 0) {
        strncpy(message + 1, text, 127);
        limit = 127;
    } else
        strncpy(message + 1, text, limit);
    message[0] = '_';
    /* The terminator uses the buffer index, including the centering prefix.
     * Keep the original unchecked limit and its final-character truncation. */
    message[limit] = 0;
    return (short)DrawMenuText(message, x, y);
}
