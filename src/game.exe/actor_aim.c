#include "actor.h"

int abs(int value);

Actor *FindAimTarget(Actor *actor, VECTOR *direction)
{
    int nearest_squared = 0x7fffffff;
    int index, distance_squared;
    Actor *found = 0, *candidate;
    VECTOR *origin;
    VECTOR delta, normalized;

    origin = GetModelWorldPoint(&actor->model->parts[1].coord, 0);
    for (index = 0; index < ActorCount; index++)
    {
        candidate = Actors[index];
        if (candidate == actor || (candidate->flags & ACTOR_SUSPENDED) ||
            candidate->state == ACTOR_STATE_HURT || candidate->state == ACTOR_STATE_DEATH)
            continue;
        setVector(&delta, candidate->position->vx - origin->vx,
                  candidate->position->vy - origin->vy,
                  candidate->position->vz - origin->vz);
        if (abs(delta.vx) > 16000 || abs(delta.vz) > 16000)
            continue;
        distance_squared = VectorNormal(&delta, &normalized);
        if (normalized.vx * direction->vx + normalized.vz * direction->vz > 0xddb3d7 &&
            distance_squared < nearest_squared)
        {
            nearest_squared = distance_squared;
            found = candidate;
        }
    }
    return found;
}
