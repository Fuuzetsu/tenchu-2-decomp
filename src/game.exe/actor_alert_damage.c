#include "actor_ai.h"

void AlertActorDamage(void)
{
    short duration[3] = {600, 450, 300};

    ActorAlertTimer = duration[GameDifficulty - 1];
}
