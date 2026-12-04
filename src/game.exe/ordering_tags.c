#include "graphics.h"

/* The second list starts at 2064, but each active list contains only 2048 tags.
 * Preserve the intervening 16-tag gap without adding a gap after the last list. */
GsOT_TAG OrderingTags[ORDERING_STORAGE_TAGS];
