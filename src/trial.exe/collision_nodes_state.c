#include "trial_map.h"

/* Published cells point into this allocation until FreeTrialMap releases it. */
TerrainNode *TrialCollisionNodes = 0;
