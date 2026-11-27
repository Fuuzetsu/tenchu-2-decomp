#include "trial_map.h"

/* The chunk builder retains vertices on these outer X/Z edges. */
const TrialTerrainBounds TrialTerrainChunkBounds = {
    -8000, 8000, -8000, 8000
};

/* Corners are selected by source X/Z signs, then rotated modulo four.
 * The builder copies these writable tables separately for every vertex. */
TrialTerrainCorners TrialTerrainCornerX = {{-1000, 1000, 1000, -1000}};
TrialTerrainCorners TrialTerrainCornerZ = {{1000, 1000, -1000, -1000}};

/* X/Y screen limits by distance band. The visibility controller's current
 * 25000..32767 lookup interval reaches only the final two authored rows. */
short TrialTerrainScreenLimits[6][2] = {
    {284, 227},
    {280, 224},
    {274, 219},
    {266, 213},
    {256, 204},
    {240, 192}
};
