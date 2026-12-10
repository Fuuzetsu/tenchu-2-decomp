#include "trial_map.h"

/* Complete 720-byte interval before TrialTerrainDefinitions. Shipped themes
 * copy at most 35 records; 36 represents storage, not a checked logical limit.
 * FindTrialTerrainVariant retains its model-count scan into adjacent storage. */
TrialTerrainGroup TrialTerrainGroups[36];
