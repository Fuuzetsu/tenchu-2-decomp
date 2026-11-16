#include "actor.h"

int SetActorHealthToMaximum(Actor *actor)
{
    actor->health = actor->max_health;
    return 0;
}
