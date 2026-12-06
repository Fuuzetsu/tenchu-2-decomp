#include "actor_ai.h"
#include "memory.h"

void *memcpy(void *destination, const void *source, unsigned int size);
void *memset(void *destination, int value, unsigned int size);

void ImportActorLayout(char *layout_bytes)
{
    VECTOR start;
    ActorPlacement *placement;
    Actor *actor;
    int i, j, kind, value;

    RemoveAllPlacedActors();
    /* The start vector uses word loads. Keep the later array copies on the
     * byte buffer: their original aligned/unaligned paths are both retained. */
    start = *(VECTOR *)layout_bytes;
    memcpy(ActorPlacements, layout_bytes + ACTOR_LAYOUT_PLACEMENTS_OFFSET,
           ACTOR_PLACEMENT_COUNT * sizeof(ActorPlacement));
    memcpy(ActorRoutes, layout_bytes + ACTOR_LAYOUT_ROUTES_OFFSET,
           ACTOR_ROUTE_COUNT * sizeof(ActorRoute));
    vfree(layout_bytes);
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
    UpdateMotion(&PlayerActor->motion, ACTOR_ACTION_NORMAL_IDLE);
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
