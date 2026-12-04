#include "actor_ai.h"
#include "memory.h"

void *memcpy(void *destination, const void *source, unsigned int size);
void *memset(void *destination, int value, unsigned int size);

void ImportActorLayout(char *layout)
{
    VECTOR start;
    ActorPlacement *placement;
    Actor *actor;
    int i, j, kind, value;

    RemoveAllPlacedActors();
    start = *(VECTOR *)layout;
    memcpy(ActorPlacements, layout + 16, ACTOR_PLACEMENT_COUNT * sizeof(ActorPlacement));
    memcpy(ActorRoutes, layout + 976, ACTOR_ROUTE_COUNT * sizeof(ActorRoute));
    vfree(layout);
    actor = PlayerActor;
    actor->position->vx = start.vx;
    actor->position->vy = start.vy;
    actor->position->vz = start.vz;
    actor->rotation->vy = start.pad;
    actor->state = ACTOR_STATE_NORMAL;
    actor->velocity.vx = 0;
    actor->velocity.vy = 0;
    actor->velocity.vz = 0;
    actor->health = actor->max_health;
    memset(&PlayerActor->pad, 0, sizeof(PlayerActor->pad));
    SetActorWeapon(PlayerActor, WEAPON_SHEATHE);
    UpdateMotion(&PlayerActor->motion, 0);
    InitCamera(PlayerActor);
    for (i = 0; i < ACTOR_PLACEMENT_COUNT; i++) {
        placement = &ActorPlacements[i];
        kind = placement->kind;
        placement->kind = -1;
        for (j = 0; (value = MapActorKinds[CurrentMap][CurrentCharacter][j]) != -1; j++) {
            if (value == kind) {
                placement->kind = value;
                break;
            }
        }
        if (placement->kind != -1)
            SetActorCollision(CreatePlacedActor(i, 0), 0);
    }
}
