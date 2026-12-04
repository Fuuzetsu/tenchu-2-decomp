#include "actor_ai.h"

/* Main-game approach control indexes these by weapon category. The trial
 * module retains the same data even though its approach callback is empty. */
short ActorCombatRanges[ACTOR_COMBAT_RANGE_COUNT][ACTOR_COMBAT_RANGE_CATEGORY_COUNT] = {
    {3000, 3500, 4000, 0, 20000},
    {2000, 2250, 2500, 0, 14000}
};
