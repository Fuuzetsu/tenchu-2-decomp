#include "graphics.h"

/* Complete repeated interval from the reference view to the drawing packets.
 * The page layout is inferred from the two active-list origins and their equal
 * 64-byte prefixes; it does not establish the original declarations. */
OrderingPageStorage OrderingPages[DRAW_BUFFER_COUNT];
