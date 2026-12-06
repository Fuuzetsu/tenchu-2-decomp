#include "item.h"

/* The draw routine tests these as bit masks. It does not stop indexing at
 * the -1 entry, which can accept any newly pressed button. */
short MissionMapRevealCommand[MISSION_MAP_REVEAL_BUTTON_COUNT + 1] = {
    PAD_SPECIAL, PAD_SPECIAL, PAD_PREVIOUS_ITEM, PAD_PREVIOUS_ITEM,
    PAD_SPECIAL, PAD_SPECIAL, PAD_NEXT_ITEM, -1
};
