#include "item.h"
#include "terrain.h"

#define GRAPPLE_TARGET_MATERIAL_MASK (TERRAIN_BLOCKER | TERRAIN_WATER)
#include "../shared/grapple_aim_trace.inc"
