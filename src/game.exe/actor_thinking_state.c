#include "actor_ai.h"

short CorpseObserverIndex = 0;
short ActorCombatPhase = 0;

/* Difficulty-minus-one divisors used by the combat item chooser. */
short ActorItemOdds[3] = {3, 6, 9};
