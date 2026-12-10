#include "trial_map.h"

/* Complete 256-byte interval before TrialMenuWideTextBuffer. Loading/freeing
 * keep their archive/theme counts, with no added clearing or bound check. */
ModelInstance *TrialTerrainSourceModels[64];
