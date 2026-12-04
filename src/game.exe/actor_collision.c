#include "actor.h"

void SetActorCollision(Actor *actor, short enabled)
{
    short index;

    if (enabled)
    {
        index = SetModelPartCollision(&actor->model->parts[0], 1);
        setVector(&ActorCollisions[index].size,
                  (short)actor->width / 2, (short)actor->height / 2,
                  (short)actor->width / 2);
        if (actor->health == 0)
        {
            SVECTOR *size = &ActorCollisions[index].size;

            size->vy /= 4;
        }
        ActorCollisions[index].owner = actor;
        ActorCollisions[index].offset.flags = COLLISION_BODY;
    }
    else
        SetModelPartCollision(&actor->model->parts[0], 0);
}
