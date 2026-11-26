#include "menu.h"

int DrawMenuText(char *text, short x, short y)
{
    char *start = text;
    int width, index;
    int code;

    /* A leading underscore requests centering and is not a glyph. */
    if (*text == '_')
        start++;
    width = 0;
    for (index = 0; (code = start[index]) != 0; index++) {
        if (code & 0x80) {
            index++;
            width += 16;
        } else
            width += 8;
    }
    if (x == MENU_TEXT_MEASURE)
        return (short)width;
    if (start != text)
        x -= width / 2;
    y -= 12;
    for (index = 0; (code = start[index]) != 0; index++) {
        if (code & 0x80) {
            index++;
            code |= start[index] << 8;
            DrawMenuGlyph(code, x, y, 0);
            x += 16;
        } else {
            DrawMenuGlyph(code, x, y, 1);
            x += 8;
        }
    }
    return 0;
}
