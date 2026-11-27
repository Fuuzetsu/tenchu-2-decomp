#include "actor_control.h"
#include "item.h"
#include "save_state.h"

ItemObject *PlaceItemUnlock(VECTOR *position, short item)
{
    ItemSlot *slot;
    ItemObject *object;
    int height, collision;

    slot = AllocateItem();
    slot->item = item;
    slot->handler = ITEM_HANDLER_UNLOCK;
    RegisterItem(slot);
    object = &slot->object;
    object->part.coord.coord = IdentityMatrix;
    *(VECTOR *)object->part.coord.coord.t = *position;
    height = GetTerrainHeight(object->part.coord.coord.t[0],
        object->part.coord.coord.t[1] - 2000, object->part.coord.coord.t[2], 1);
    if (height != TERRAIN_MISSING)
        object->part.coord.coord.t[1] = height;
    object->part.rotation.pad = -1;
    collision = SetModelPartCollision(&object->part, 1);
    setVector(&ActorCollisions[collision].size, 400, 400, 400);
    ActorCollisions[collision].owner = 0;
    ActorCollisions[collision].offset.flags = item | COLLISION_OBJECT | COLLISION_NON_SOLID;
    return object;
}

void ControlItemUnlock(ItemSlot *slot)
{
    ItemObject *object = &slot->object;
    int item = slot->item;
    short collision;

    slot->item = ITEM_UNLOCK_BOX;
    DrawItem(slot);
    slot->item = item;
    if (ActorCollisions[object->part.rotation.pad].position.pad) {
        NextModelCollision(0, 0);
        while ((collision = NextModelCollision(&object->part, -1)) >= 0) {
            if (ActorCollisions[collision].offset.flags & COLLISION_BODY) {
                CurrentActor = ActorCollisions[collision].owner;
                if (CurrentActor == PlayerActor && CurrentActor->state < ACTOR_STATE_JUMP &&
                    CurrentActor->motion.action != ACTOR_ACTION_WATER_JUMP_OUT) {
                    CurrentActorRotation = CurrentActor->rotation;
                    CurrentActorMotion = &CurrentActor->motion;
                    if (CameraMode != CAMERA_WAIT_RECOVERY && CameraMode != CAMERA_HOLD && !(CurrentActor->flags & ACTOR_AIRBORNE))
                        ChangeCurrentActorAction(
                            (unsigned int)((unsigned short)CurrentActor->motion.action -
                                ACTOR_ACTION_UNDERWATER_STROKE) < 3 ?
                            ACTOR_ACTION_UNDERWATER_PICKUP : ACTOR_ACTION_PICKUP_ITEM, 1);
                    PlayActorSound((VECTOR *)object->part.coord.coord.t, 7);
                    SaveState->stock[SaveState->selected_character][slot->item] = 0;
                    CurrentActor->inventory[slot->item]++;
                    NotifyItemPickup(slot->item);
                    RefreshActorItemSelection(CurrentActor);
                    SetModelPartCollision(&object->part, 0);
                    RemoveItem(slot);
                }
            }
        }
    }
}
