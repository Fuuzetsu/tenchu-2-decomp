#include "menu_font.h"

/* Wide expansion writes thirty words and clears words 30 and 31.
 * Narrow expansion also retains its extra clear at word 16. */
unsigned long MenuGlyphPixels[32];
