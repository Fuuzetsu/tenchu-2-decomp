#include "actor_ai.h"

Actor *CreatePlacedActor(int index, short thinking)
{
    ActorPlacement *placement = &ActorPlacements[index];
    Actor *actor;

    if (placement->kind == -1)
        return 0;
    actor = CreateActor(placement->kind, &ActorPlacementOrigin);
    if (UpdateMotion(&actor->motion, ACTOR_ACTION_DRAW_WEAPON) < 0) {
        UpdateMotion(&actor->motion, ACTOR_ACTION_READY_IDLE);
        actor->state = ACTOR_STATE_READY;
        actor->flags |= ACTOR_AWARENESS_COMBAT;
        SetActorWeapon(actor, WEAPON_DRAW);
    } else
        UpdateMotion(&actor->motion, ACTOR_ACTION_NORMAL_IDLE);
    actor->position->vx = placement->x;
    actor->position->vy = placement->y;
    actor->position->vz = placement->z;
    if ((unsigned int)(actor->kind - 0x6a) < 5 || (actor->kind & ACTOR_KIND_GROUP_MASK) == 0x10)
        actor->target = 0;
    else
        actor->target = PlayerActor;
    actor->home = *actor->position;
    if (thinking)
        actor->flags |= SetupActorThinking(&actor->thinking, placement->thinking);
    else
        actor->flags |= SetupActorThinking(&actor->thinking, ACTOR_THINK_IGNORE);
    actor->rotation->vy = placement->yaw;
    actor->thinking.patrol.wait = 0;
    actor->thinking.patrol.index = 0;
    if (placement->route <= 0)
        actor->thinking.patrol.points = 0;
    else
        CreateActorPatrol(actor, placement);
    actor->thinking.id = index;
    SetupActorInventory(actor);
    placement->actor_index = ActorCount - 1;
    return actor;
}
