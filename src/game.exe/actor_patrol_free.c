#include "actor_ai.h"
#include "memory.h"

void FreeActorPatrol(Actor *actor)
{
    if (actor->thinking.patrol.points) {
        vfree(actor->thinking.patrol.points);
        actor->thinking.patrol.points = 0;
    }
}
