#include "actor.h"

int NextModelCollision(ModelPart *part, short index)
{
    ActorCollision *body, *contact;

    if (part == 0)
    {
        ModelCollisionCursor = -1;
        return -1;
    }
    if (part->rotation.pad < 0)
        return -1;
    body = &ActorCollisions[part->rotation.pad];
    if (body->position.pad == 0)
        return -1;
    if (index < 0)
    {
        for (index = ModelCollisionCursor + 1;
             index < ACTOR_COLLISION_CAPACITY &&
             !((body->contact_bits[index >> 3] >> (index & 7)) & 1);
             index++)
            ;
    }

    /* Direct requests bypass the bit mask and the active collision count. */
    ModelCollisionCursor = index;
    if (index >= ACTOR_COLLISION_CAPACITY)
        return -1;
    contact = &ActorCollisions[index];
    /* Each difference narrows to a signed halfword; pad is left unchanged. */
    CurrentCollisionDistance.vx = contact->position.vx - body->position.vx;
    CurrentCollisionDistance.vy = contact->position.vy - body->position.vy;
    CurrentCollisionDistance.vz = contact->position.vz - body->position.vz;
    return index;
}
