#include "actor_ai.h"

int abs(int value);

int GetActorPlayerDistance(Actor *actor)
{
    int x = PlayerActor->position->vx - actor->position->vx;
    int y = PlayerActor->position->vy - actor->position->vy;
    int z = PlayerActor->position->vz - actor->position->vz;

    if (abs(x) >= 32767 || abs(z) >= 32767)
        return ACTOR_RADAR_DISTANCE_NONE;
    return SquareRoot0(x * x + y * y + z * z);
}
