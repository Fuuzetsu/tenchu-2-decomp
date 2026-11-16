#include "mission_results.h"

void DrawResultNumber(char *text, short x, short y)
{
    unsigned char v;
    int digit;
    char *cursor;

    ResultNumberSprite->x = x;
    ResultNumberSprite->y = y;
    v = ResultNumberSprite->v;
    for (cursor = text; *cursor; cursor++) {
        if (*cursor != ' ') {
            if (*cursor == '+')
                digit = 10;
            else if (*cursor == '-')
                digit = 11;
            else
                digit = *cursor - '0';
            ResultNumberSprite->v = v + ResultNumberSprite->h * digit;
            DrawSprite(ResultNumberSprite, 0);
        }
        ResultNumberSprite->x += 8;
    }
    ResultNumberSprite->v = v;
}
