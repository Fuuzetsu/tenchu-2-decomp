#include "actor_ai.h"

void *memset(void *destination, int value, unsigned int size);

Actor *ResetPlacedActor(int index, short free_patrol)
{
    ActorPlacement *placement;
    Actor *actor;

    if (ActorPlacements[index].kind == -1)
        return 0;
    placement = &ActorPlacements[index];
    actor = Actors[placement->actor_index];
    if (free_patrol)
        FreeActorPatrol(actor);
    actor->position->vx = placement->x;
    actor->position->vy = placement->y;
    actor->position->vz = placement->z;
    actor->rotation->vy = placement->yaw;
    actor->velocity.vx = 0;
    actor->velocity.vy = 0;
    actor->velocity.vz = 0;
    if ((unsigned int)(actor->kind - 0x6a) < 5 || (actor->kind & ACTOR_KIND_GROUP_MASK) == 0x10)
        actor->target = 0;
    else
        actor->target = PlayerActor;
    actor->state = ACTOR_STATE_NORMAL;
    actor->health = actor->max_health;
    memset(&actor->pad, 0, sizeof(actor->pad));
    memset(&actor->thinking, 0, sizeof(actor->thinking));
    actor->thinking.id = index;
    SetActorWeapon(actor, WEAPON_SHEATHE);
    actor->flags = 0;
    actor->flags |= SetupActorThinking(&actor->thinking, placement->thinking);
    if (UpdateMotion(&actor->motion, ACTOR_ACTION_DRAW_WEAPON) < 0) {
        UpdateMotion(&actor->motion, ACTOR_ACTION_READY_IDLE);
        actor->state = ACTOR_STATE_READY;
        actor->flags |= ACTOR_AWARENESS_COMBAT;
        SetActorWeapon(actor, WEAPON_DRAW);
    } else
        UpdateMotion(&actor->motion, ACTOR_ACTION_NORMAL_IDLE);
    SetActorCollision(actor, 0);
    SetupActorInventory(actor);
    if (placement->route <= 0)
        actor->thinking.patrol.points = 0;
    else
        CreateActorPatrol(actor, placement);
    return actor;
}
