#include "trial_map.h"

/* Row-major 3-by-3 neighbors. The unused center has zero entries. Each test
 * selects the neighbor's facing edge; a zero intersection extends our cutout. */
unsigned short TrialFootprintNeighborTests[9] = {
    0x0008, 0x0006, 0x0001,
    0x0880, 0x0000, 0x0110,
    0x8000, 0x6000, 0x1000
};

unsigned short TrialFootprintNeighborMasks[9] = {
    0x8eef, 0x9fff, 0x177f,
    0xfeef, 0x0000, 0xf77f,
    0xfee8, 0xfff9, 0xf771
};

/* Only these raised masks become plain rectangles. Each hexadecimal digit is
 * one row of the 4-by-4 mask; zero terminates the ordered search. */
short TrialRectangularFootprints[20] = {
    TRIAL_FOOTPRINT_CENTER_MASK, 0x0ee0, 0x6660, 0x0666, 0x0770,
    0x7770, 0x0777, (short)0xeee0, 0x0eee,
    TRIAL_FOOTPRINT_X_STRIP_MASK, TRIAL_FOOTPRINT_Z_STRIP_MASK, 0x0fff, (short)0xfff0,
    (short)0xeeee, 0x7777, TRIAL_FOOTPRINT_LOW_Z_MASK, TRIAL_FOOTPRINT_LOW_X_MASK,
    (short)TRIAL_FOOTPRINT_HIGH_Z_MASK, (short)TRIAL_FOOTPRINT_HIGH_X_MASK, 0
};
