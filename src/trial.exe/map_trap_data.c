#include "trial_map.h"

/* Rotation order is +Z, +X, -Z, -X. The probe is displaced one cell width in
 * collision units; the spawned trap is displaced half a cell width in world
 * units (ten world units per collision unit). Keep both tables. */
short TrialTrapProbeOffsets[4][2] = {
    {0, 200}, {200, 0}, {0, -200}, {-200, 0}
};

short TrialTrapActionOffsets[4][2] = {
    {0, 1000}, {1000, 0}, {0, -1000}, {-1000, 0}
};
