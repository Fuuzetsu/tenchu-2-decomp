#include "actor_ai.h"

short CorpseObserverIndex = 0;
short ActorCombatPhase = 0;

/* Difficulty-minus-one divisors used by the combat item chooser. Its original
 * unchecked zero-difficulty index reads the preceding ActorCombatPhase. */
short ActorItemOdds[3] = {3, 6, 9};
