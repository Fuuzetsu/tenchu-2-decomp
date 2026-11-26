#include "menu_font.h"

unsigned long *ExpandMenuGlyph(unsigned char *bits, int narrow)
{
    unsigned char *output = (unsigned char *)MenuGlyphPixels;
    int bytes = 30;
    int index, pair;
    unsigned int value;

    if (narrow)
        bytes = 15;
    for (index = 0; index < bytes; index++) {
        value = *bits++;
        for (pair = 3; pair >= 0; pair--) {
            /* Expand two monochrome bits into two 4-bit palette indices. */
            *output++ = ((value & 0x80) >> 7) + ((value & 0x40) >> 2);
            value <<= 2;
        }
    }
    MenuGlyphPixels[index + 1] = 0;
    MenuGlyphPixels[index] = 0;
    return MenuGlyphPixels;
}
