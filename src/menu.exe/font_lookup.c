#include "menu_font.h"

unsigned char *FindMenuExtendedGlyph(unsigned short code)
{
    int index;
    unsigned short glyph_code;

    for (index = 0; (glyph_code = MenuExtendedGlyphs[index].code) != 0; index++) {
        if (code == glyph_code)
            break;
    }
    /* An unknown code uses the terminating record's bitmap. */
    return MenuExtendedGlyphs[index].bits;
}
