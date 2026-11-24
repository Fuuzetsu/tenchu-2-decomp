#include "particle_burst.h"

/* Point and rectangle emitters retain separate, initially identical tables. */
int PointBurstWeights[12][4] = {
    {16, 0, 0, 0},
    {8, 8, 0, 0},
    {0, 16, 0, 0},
    {6, 4, 4, 2},
    {4, 6, 2, 4},
    {8, 0, 8, 0},
    {0, 8, 0, 8},
    {4, 2, 6, 4},
    {2, 4, 6, 4},
    {0, 0, 16, 0},
    {0, 0, 8, 8},
    {0, 0, 0, 16}
};

int PointBurstShifts[12] = {0, 1, 0, 2, 2, 1, 1, 2, 2, 0, 1, 0};

int RectangleBurstWeights[12][4] = {
    {16, 0, 0, 0},
    {8, 8, 0, 0},
    {0, 16, 0, 0},
    {6, 4, 4, 2},
    {4, 6, 2, 4},
    {8, 0, 8, 0},
    {0, 8, 0, 8},
    {4, 2, 6, 4},
    {2, 4, 6, 4},
    {0, 0, 16, 0},
    {0, 0, 8, 8},
    {0, 0, 0, 16}
};

int RectangleBurstShifts[12] = {0, 1, 0, 2, 2, 1, 1, 2, 2, 0, 1, 0};
