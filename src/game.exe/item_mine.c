#include "actor_ai.h"
#include "actor_control.h"
#include "item.h"

void *PlaceActorMine(Actor *actor)
{
    ItemSlot *slot;
    ItemObject *object;
    VECTOR *position;
    int height, collision;

    slot = AllocateItem();
    slot->item = ITEM_MINE;
    slot->handler = ITEM_HANDLER_MINE;
    RegisterItem(slot);
    object = &slot->object;
    position = GetModelWorldPoint(&actor->model->parts[11].coord, 0);
    GetMoveVector(&object->velocity, 1, 0, actor->rotation->vy);
    object->part.coord.coord = IdentityMatrix;
    *(VECTOR *)object->part.coord.coord.t = *position;
    object->part.rotation.vy = actor->rotation->vy;
    object->owner = actor;
    object->state = 0;
    object->velocity.pad = 16;
    object->part.coord.coord.t[0] += object->velocity.vx >> 3;
    object->part.coord.coord.t[2] += object->velocity.vz >> 3;
    height = GetTerrainHeight(object->part.coord.coord.t[0],
        object->part.coord.coord.t[1] - 1000, object->part.coord.coord.t[2], TERRAIN_HEIGHT_UNCACHED);
    if (height == TERRAIN_MISSING || (TerrainCurrentNode->material & TERRAIN_WATER)) {
        actor->inventory[ITEM_MINE]++;
        PlayActorSound((VECTOR *)object->part.coord.coord.t, ACTOR_SOUND_ITEM_UNAVAILABLE);
        RemoveItem(slot);
        return 0;
    }
    object->floor_height = height;
    object->part.coord.coord.t[1] = height;
    object->part.rotation.pad = -1;
    collision = SetModelPartCollision(&object->part, 1);
    setVector(&ActorCollisions[collision].size, 400, 400, 400);
    ActorCollisions[collision].owner = 0;
    ActorCollisions[collision].offset.flags = COLLISION_WEAPON | COLLISION_OBJECT | OBJECT_HIT_MINE;
    return object;
}

void ControlMine(ItemSlot *slot)
{
    ItemObject *object = &slot->object;
    int height;
    short collision;
    unsigned short flags;

    height = GetTerrainHeight(object->part.coord.coord.t[0],
        object->part.coord.coord.t[1] - 300, object->part.coord.coord.t[2], TERRAIN_HEIGHT_UNCACHED);
    if (height != TERRAIN_MISSING) {
        object->floor_height = height;
        object->part.coord.coord.t[1] = height;
        if (TerrainCurrentNode->material & TERRAIN_WATER) {
            SetModelPartCollision(&object->part, 0);
            RemoveItem(slot);
        }
    }
    object->part.coord.flg = 0;
    DrawItem(slot);
    if (object->ticks) {
        setVector(&ActorCollisions[object->part.rotation.pad].size,
            object->ticks * 1000, object->ticks * 1000, object->ticks * 1000);
        if (++object->ticks > 4) {
            SetModelPartCollision(&object->part, 0);
            RemoveItem(slot);
        }
    } else if (ActorCollisions[object->part.rotation.pad].position.pad) {
        NextModelCollision(0, 0);
        while ((collision = NextModelCollision(&object->part, -1)) >= 0) {
            flags = ActorCollisions[collision].offset.flags;
            if ((flags & COLLISION_BODY) || ((flags & COLLISION_WEAPON) && (flags & (COLLISION_BLAST | COLLISION_PAIRED_IMPACT)))) {
                SpawnExplosion((VECTOR *)object->part.coord.coord.t, EXPLOSION_LARGE);
                SetActorAlertPosition(ACTOR_ALERT_FULL_DURATION,
                    (VECTOR *)object->part.coord.coord.t);
                ActorCollisions[object->part.rotation.pad].offset.flags |= COLLISION_BLAST;
                object->ticks = 1;
                break;
            }
        }
    }
}
