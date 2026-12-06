#include "actor.h"

int abs(int value);
void *memset(void *target, int value, unsigned int size);

/* The transform pass uses the matrix, then pair testing reuses its first
 * sixteen bytes for a position. The active-index list follows the full matrix. */
typedef struct ActorCollisionScratchpad {
    union {
        MATRIX matrix;
        VECTOR position;
    } transform;
    short active[ACTOR_COLLISION_CAPACITY];
} ActorCollisionScratchpad;

#define COLLISION_SCRATCHPAD ((ActorCollisionScratchpad *)0x1f800000)

void ComputeActorCollisions(void)
{
    short *active = COLLISION_SCRATCHPAD->active;
    VECTOR *position = &COLLISION_SCRATCHPAD->transform.position;
    MATRIX *matrix = &COLLISION_SCRATCHPAD->transform.matrix;
    ActorCollision *first, *second, *last;
    short i = 0, j, count;

    first = ActorCollisions;
    last = ActorCollisions + ActorCollisionCount - 1;
    for (; i < ActorCollisionCount; i++, first++)
    {
        if (first->offset.flags & COLLISION_REMOVED)
        {
            while (first != last && (last->offset.flags & COLLISION_REMOVED))
            {
                ActorCollisionCount--;
                last--;
            }
            ActorCollisionCount--;
            if (first != last)
            {
                /* Explicit contact queries can still read the vacated tail. */
                *first = *last--;
                first->part->rotation.pad = i;
            }
        }
    }

    count = 0;
    for (i = 0, first = ActorCollisions; i < ActorCollisionCount; i++, first++)
    {
        /* Disabled entries retain their previous bits and contact count. */
        if (!(first->offset.flags & COLLISION_DISABLED))
        {
            memset(first->contact_bits, 0, sizeof(first->contact_bits));
            GsGetLw(&first->part->coord, matrix);
            GsSetLsMatrix(matrix);
            RotTrans((SVECTOR *)&first->offset, &first->position, 0);
            first->position.pad = 0;
            active[count++] = i;
        }
    }

    for (i = 0; i < count; i++)
    {
        first = &ActorCollisions[active[i]];
        *position = first->position;
        for (j = i + 1; j < count; j++)
        {
            second = &ActorCollisions[active[j]];
            if (first->owner == second->owner && first->owner != 0)
                continue;
            if (abs(position->vy - second->position.vy) > first->size.vy + second->size.vy)
                continue;
            if (abs(position->vx - second->position.vx) > first->size.vx + second->size.vx)
                continue;
            if (abs(position->vz - second->position.vz) > first->size.vz + second->size.vz)
                continue;
            first->contact_bits[active[j] >> 3] |= 1 << (active[j] & 7);
            second->contact_bits[active[i] >> 3] |= 1 << (active[i] & 7);
            first->position.pad++;
            second->position.pad++;
        }
    }
}
