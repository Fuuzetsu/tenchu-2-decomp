#include "trial_map.h"

/* Complete 256-byte interval before TrialTerrainHeaderTemplate. Shipped themes
 * fill at most 63 records; the original declaration's bound is unknown. */
TrialTerrainDefinition TrialTerrainDefinitions[64];
