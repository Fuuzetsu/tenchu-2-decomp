#include "actor_ai.h"
#include "camera.h"
#include "item.h"

void *PlaceActorColoredRice(Actor *actor)
{
    ItemSlot *slot;
    ItemObject *object;
    VECTOR *position;
    int i, height;

    for (i = 0; i < ITEM_RICE_MARKER_COUNT; i++) {
        if (!ItemMarkerPositions[i])
            break;
    }
    if (i >= ITEM_RICE_MARKER_COUNT)
        return 0;
    slot = AllocateItem();
    slot->item = ITEM_COLORED_RICE;
    slot->handler = ITEM_HANDLER_COLORED_RICE;
    RegisterItem(slot);
    object = &slot->object;
    position = GetModelWorldPoint(&actor->model->parts[11].coord, 0);
    GetMoveVector(&object->velocity, 1, 0, actor->rotation->vy);
    object->part.coord.coord = IdentityMatrix;
    *(VECTOR *)object->part.coord.coord.t = *position;
    object->owner = actor;
    object->part.coord.coord.t[0] += object->velocity.vx >> 3;
    object->part.coord.coord.t[2] += object->velocity.vz >> 3;
    height = GetTerrainHeight(object->part.coord.coord.t[0],
        object->part.coord.coord.t[1], object->part.coord.coord.t[2], TERRAIN_HEIGHT_UNCACHED);
    if (height == TERRAIN_MISSING || (TerrainCurrentNode->material & TERRAIN_WATER)) {
        actor->inventory[ITEM_COLORED_RICE]++;
        PlayActorSound((VECTOR *)object->part.coord.coord.t, ACTOR_SOUND_ITEM_UNAVAILABLE);
        RemoveItem(slot);
        return 0;
    }
    object->floor_height = height;
    object->part.coord.coord.t[1] = height;
    for (i = 0; i < ITEM_RICE_MARKER_COUNT; i++) {
        if (!ItemMarkerPositions[i]) {
            object->state = i;
            ItemMarkerPositions[i] = (VECTOR *)object->part.coord.coord.t;
            break;
        }
    }
    object->part.rotation.pad = -1;
    i = SetModelPartCollision(&object->part, 1);
    setVector(&ActorCollisions[i].size, 200, 400, 200);
    ActorCollisions[i].offset.flags = COLLISION_OBJECT | COLLISION_NON_SOLID | OBJECT_HIT_COLORED_RICE;
    return object;
}

void ControlColoredRice(ItemSlot *slot)
{
    ItemObject *object = &slot->object;
    int height;
    short collision;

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
    ItemModels[ITEM_COLORED_RICE] = ColoredRiceModels[object->state];
    DrawItem(slot);
    if (ActorCollisions[object->part.rotation.pad].position.pad) {
        NextModelCollision(0, 0);
        while ((collision = NextModelCollision(&object->part, -1)) >= 0) {
            if (ActorCollisions[collision].offset.flags & COLLISION_BODY) {
                CurrentActor = ActorCollisions[collision].owner;
                if (CurrentActor == object->owner && CurrentActor->state < ACTOR_STATE_JUMP &&
                    CurrentActor->motion.action != ACTOR_ACTION_WATER_JUMP_OUT) {
                    ItemMarkerPositions[object->state] = 0;
                    if (!(CurrentActor->flags & ACTOR_STATUS_MASK) &&
                        CurrentActor->state != ACTOR_STATE_HURT &&
                        CurrentActor->state != ACTOR_STATE_DEATH) {
                        CurrentActorRotation = CurrentActor->rotation;
                        CurrentActorMotion = &CurrentActor->motion;
                        if (CameraMode != CAMERA_WAIT_RECOVERY && CameraMode != CAMERA_HOLD &&
                            !(CurrentActor->flags &
                                (ACTOR_AIRBORNE | ACTOR_IN_WATER | ACTOR_BLOCKER_CONTACT)))
                            ChangeCurrentActorAction(ACTOR_ACTION_PICKUP_ITEM, 1);
                        CurrentActor->inventory[slot->item]++;
                        NotifyItemPickup(slot->item);
                        RefreshActorItemSelection(CurrentActor);
                        PlayActorSound((VECTOR *)object->part.coord.coord.t, 7);
                        SetModelPartCollision(&object->part, 0);
                        RemoveItem(slot);
                    }
                }
            }
        }
    }
}
