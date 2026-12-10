#include "trial_map.h"

/* The chunk builder retains vertices on these outer X/Z edges. */
const TrialTerrainBounds TrialTerrainChunkBounds = {
    -TRIAL_TERRAIN_CHUNK_WORLD_HALF_SIZE, TRIAL_TERRAIN_CHUNK_WORLD_HALF_SIZE,
    -TRIAL_TERRAIN_CHUNK_WORLD_HALF_SIZE, TRIAL_TERRAIN_CHUNK_WORLD_HALF_SIZE
};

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
