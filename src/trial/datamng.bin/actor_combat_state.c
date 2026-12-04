#include "actor_ai.h"

short ActorCombatPhase = 0;

/* These main-game approach distances and item-choice divisors remain resident
 * even though both corresponding trial routines only return zero. */
short ActorCombatRanges[ACTOR_COMBAT_RANGE_COUNT][ACTOR_COMBAT_RANGE_CATEGORY_COUNT] = {
    {3000, 3500, 4000, 0, 20000},
    {2000, 2250, 2500, 0, 14000}
};

short ActorItemOdds[3] = {3, 6, 9};
