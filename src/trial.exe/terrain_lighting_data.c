#include "trial_map.h"

/* Cache channels descend through the two sets of cell heights. */
short TrialTerrainLightHeights[TRIAL_TERRAIN_LIGHT_CHANNELS] = {
    12, 10, 9, 8, 7, 6, 5, 4, 3, 2, 0
};

/* Four-bit masks describe the neighboring cells above a sample. */
short TrialTerrainLightMaskOffsets[16] = {
    0, 0, 0, -6, 0, -6, -40, -48,
    0, -40, -6, -48, -6, -48, -48, -48
};

unsigned char TrialTerrainLightBase[TRIAL_TERRAIN_LIGHT_CHANNELS] = {
    32, 64, 80, 96, 112, 128, 112, 96, 80, 64, 32
};

/* Corner offsets in the 33-column sample cache: 0/1 and the next row's 33/34.
 * The slope rows select three vertices for each of the four rotations. */
short TrialTerrainSlopeSampleOffsets[2][4][3] = {
    {
        {0, 0, 1}, {1, 1, 34}, {34, 34, 33}, {33, 33, 0}
    },
    {
        {1, 0, 1}, {34, 1, 34}, {33, 34, 33}, {0, 33, 0}
    }
};

/* Two banks of six face kinds, each containing four corner selections. */
short TrialTerrainFaceSampleOffsets[TRIAL_TERRAIN_FACE_BANK_COUNT][TRIAL_TERRAIN_FACE_KIND_COUNT][4] = {
    {
        {1, 0, 1, 0}, {34, 1, 34, 1}, {33, 34, 33, 34},
        {0, 33, 0, 33}, {0, 1, 34, 33}, {33, 34, 1, 0}
    },
    {
        {0, 1, 0, 1}, {1, 34, 1, 34}, {34, 33, 34, 33},
        {33, 0, 33, 0}, {0, 1, 33, 34}, {33, 34, 0, 1}
    }
};

/* Face level to cache-channel index; these entries are not physical heights. */
short TrialTerrainShadeChannels[TRIAL_TERRAIN_FACE_BANK_COUNT][TRIAL_TERRAIN_FACE_LEVEL_COUNT] = {
    {5, 4, 3, 2, 1, 1, 0, 0},
    {5, 6, 7, 8, 9, 9, 10, 10}
};
