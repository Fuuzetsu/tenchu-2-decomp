#include "actor_ai.h"

void AlertActorDamage(void)
{
    /* Only these six bytes initialize the local array. The two remaining
     * bytes in its stack slot stay indeterminate; image padding is not a
     * fourth duration, and difficulty indexing remains unchecked. */
    short duration[3] = {600, 450, 300};

    ActorAlertTimer = duration[GameDifficulty - 1];
}
