#include "menu_font.h"
#include "model_draw.h"

int AllocateMenuGlyph(unsigned short *x, unsigned short *y, int narrow)
{
    short column, row;

    /* Wide glyphs begin on an even slot and consume two slots. */
    if (!narrow)
        MenuGlyphCursor = (MenuGlyphCursor + 1) & ~1;
    column = MenuFontRegions[DrawingPage].x +
             (MenuGlyphCursor % (MenuFontRegions[DrawingPage].w / 2)) * 2;
    row = MenuFontRegions[DrawingPage].y +
          (MenuGlyphCursor / (MenuFontRegions[DrawingPage].w / 4)) * 16;
    /* Keep the original page-edge padding and different fallback divisor. */
    if (64 - (column & 63) <= 4) {
        MenuGlyphCursor = (MenuGlyphCursor + 2) & ~1;
        column = MenuFontRegions[DrawingPage].x +
                 (MenuGlyphCursor % (MenuFontRegions[DrawingPage].w / 4)) * 4;
        row = MenuFontRegions[DrawingPage].y +
              (MenuGlyphCursor / (MenuFontRegions[DrawingPage].w / 4)) * 16;
    }
    MenuGlyphCursor++;
    if (!narrow)
        MenuGlyphCursor++;
    *x = column;
    *y = row;
    return MenuGlyphCursor;
}
