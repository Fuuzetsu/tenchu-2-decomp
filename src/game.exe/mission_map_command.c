#include "item.h"

/* The draw routine tests these as bit masks. It does not stop indexing at
 * the -1 entry, which can accept any newly pressed button. */
short MissionMapRevealCommand[8] = {
    0x2000, 0x2000, 0x0200, 0x0200, 0x2000, 0x2000, 0x0100, -1
};
