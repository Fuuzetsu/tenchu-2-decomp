#include "item.h"

int abs(int value);

Actor *FindTeleportTarget(Actor *owner, int range)
{
    Actor *actor, *nearest = 0;
    int i, distance, best = 0x7fffffff;
    VECTOR delta;

    for (i = 0; i < ActorCount; i++) {
        actor = Actors[i];
        if (actor != owner && (actor->flags & (ACTOR_VISIBLE | ACTOR_SUSPENDED)) == ACTOR_VISIBLE &&
            actor != PlayerActor && actor->state != ACTOR_STATE_DEATH &&
            (actor->kind & 0xf0) != 0x60 && (actor->kind & 0xf0) != 0 &&
            (actor->kind & 0xf0) != 0x10) {
            delta.vy = actor->position->vy - owner->position->vy;
            if (abs(delta.vy) <= 4000) {
                delta.vx = Actors[i]->position->vx - owner->position->vx;
                delta.vz = Actors[i]->position->vz - owner->position->vz;
                distance = SquareRoot0(delta.vx * delta.vx + delta.vy * delta.vy +
                    delta.vz * delta.vz);
                if (distance < best) {
                    best = distance;
                    nearest = Actors[i];
                }
            }
        }
    }
    if (abs(range) < best)
        nearest = 0;
    return nearest;
}
