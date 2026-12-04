#include "actor_ai.h"
#include "memory.h"

void RemovePlacedActor(int index)
{
    ActorPlacement *placement = &ActorPlacements[index];
    Actor *actor;
    int i;

    if (placement->kind == -1)
        return;
    actor = Actors[placement->actor_index];
    if (actor == ActorUnknownE848)
        ActorUnknownE848 = 0;
    FreeActorPatrol(actor);
    ClearActorPlacementRoute(index);
    SetActorCollision(actor, 0);
    SetupMotionManager(&actor->motion, 0, 0);
    for (i = 0; i < ACTOR_WEAPON_MODEL_COUNT; i++)
        if (actor->weapons[i])
            FreeModelInstance(actor->weapons[i]);
    if (actor->model)
        FreeModelInstance(actor->model);
    vfree(actor);
    for (i = 0; i < ActorCount; i++)
        if (Actors[i] == actor)
            break;
    if (i < ActorCount) {
        /* Keep the slot read after decrement, including removal of the tail. */
        Actors[i] = Actors[--ActorCount];
        placement->kind = -1;
        placement = &ActorPlacements[Actors[i]->thinking.id];
        placement->actor_index = i;
    }
}
