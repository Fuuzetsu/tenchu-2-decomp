#include "mission_results.h"

void DrawResultNumber(char *text, short x, short y)
{
    unsigned char v;
    int digit;
    char *cursor;

    ResultNumberSprite->x = x;
    ResultNumberSprite->y = y;
    v = ResultNumberSprite->v;
    if (*text) {
        cursor = text;
        do {
            if (*cursor != ' ') {
                if (*cursor == '+')
                    digit = RESULT_NUMBER_PLUS;
                else if (*cursor == '-')
                    digit = RESULT_NUMBER_MINUS;
                else
                    digit = *cursor - '0';
                ResultNumberSprite->v = v + ResultNumberSprite->h * digit;
                DrawSprite(ResultNumberSprite, 0);
            }
            ResultNumberSprite->x += RESULT_NUMBER_ADVANCE;
        } while (*++cursor);
    }
    ResultNumberSprite->v = v;
}
