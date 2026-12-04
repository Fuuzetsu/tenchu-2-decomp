#include "actor.h"

int abs(int value);

Actor *FindActor(Actor *actor, int kind_or_range)
{
    Actor *found = 0;
    int nearest = 0x7fffffff;
    int index, distance;
    VECTOR delta;

    if (abs(kind_or_range) & ~255)
    {
        for (index = 0; index < ActorCount; index++)
        {
            if (Actors[index] == actor || (Actors[index]->flags & ACTOR_SUSPENDED))
                continue;
            if (kind_or_range < 0)
            {
                if (Actors[index] == PlayerActor || Actors[index]->health <= 0 ||
                    (Actors[index]->kind & ACTOR_KIND_GROUP_MASK) == 0x60 ||
                    (Actors[index]->kind & ACTOR_KIND_GROUP_MASK) == 0 ||
                    (Actors[index]->kind & ACTOR_KIND_GROUP_MASK) == 0x10)
                    continue;
            }
            setVector(&delta, Actors[index]->position->vx - actor->position->vx,
                      Actors[index]->position->vy - actor->position->vy,
                      Actors[index]->position->vz - actor->position->vz);
            if (abs(delta.vx) > 32767 || abs(delta.vz) > 32767)
                continue;
            distance = SquareRoot0(delta.vx * delta.vx + delta.vy * delta.vy +
                                   delta.vz * delta.vz);
            if (distance < nearest)
            {
                nearest = distance;
                found = Actors[index];
            }
        }
        if (nearest > abs(kind_or_range))
            found = 0;
    }
    else
    {
        for (index = 0; index < ActorCount; index++)
            if (Actors[index]->kind == abs(kind_or_range))
                return Actors[index];
    }
    return found;
}
