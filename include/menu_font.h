#ifndef TENCHU2_MENU_FONT_H
#define TENCHU2_MENU_FONT_H

#include "menu.h"

typedef struct MenuExtendedGlyph {
    unsigned short code;
    unsigned char bits[30];
} MenuExtendedGlyph;

extern MenuExtendedGlyph MenuExtendedGlyphs[];
extern unsigned long MenuGlyphPixels[32];

unsigned char *FindMenuExtendedGlyph(unsigned short code);
unsigned long *ExpandMenuGlyph(unsigned char *bits, int narrow);
void InitMenuFontRegions(void);

#endif
