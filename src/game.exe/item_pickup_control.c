#include "actor_ai.h"
#include "actor_control.h"
#include "item.h"
#include "save_state.h"

void ControlThrownPickup(ItemSlot *slot)
{
    ItemObject *object = &slot->object;
    int result;
    short collision;
    unsigned short flags;

    result = UpdateItemMotion(object);
    if (result < 0) {
        SetModelPartCollision(&object->part, 0);
        RemoveItem(slot);
    } else {
        if (result) {
            ActorCollisions[object->part.rotation.pad].owner = 0;
            slot->handler = 24;
            object->ticks = 0;
        }
        object->part.coord.flg = 0;
        DrawItem(slot);
        if (ActorCollisions[object->part.rotation.pad].position.pad) {
            NextModelCollision(0, 0);
            while ((collision = NextModelCollision(&object->part, -1)) >= 0) {
                flags = ActorCollisions[collision].offset.flags;
                if (!(flags & 0x200)) {
                    if (!(flags & 0x2000))
                        object->state = 0;
                }
            }
        }
    }
}

void ControlItemPickup(ItemSlot *slot)
{
    ItemObject *object = &slot->object;
    int height;
    short collision;
    unsigned short flags;

    height = GetTerrainHeight(object->part.coord.coord.t[0],
        object->part.coord.coord.t[1] - 300, object->part.coord.coord.t[2], 2);
    if (height != TERRAIN_MISSING) {
        object->floor_height = height;
        if (height != object->part.coord.coord.t[1])
            slot->handler = 25;
    }
    DrawItem(slot);
    if (ActorCollisions[object->part.rotation.pad].position.pad) {
        NextModelCollision(0, 0);
        while ((collision = NextModelCollision(&object->part, -1)) >= 0) {
            flags = ActorCollisions[collision].offset.flags;
            if (flags & 0x2000) {
                if (!(ActorCollisions[object->part.rotation.pad].offset.flags & 0x4000) ||
                    object->owner == ActorCollisions[collision].owner) {
                    CurrentActor = ActorCollisions[collision].owner;
                    if ((CurrentActor->kind & 0xf0) != 0x70 &&
                        CurrentActor->kind != 0xe5 && CurrentActor->kind != 0x1a &&
                        !(CurrentActor->flags & 0xf00) && CurrentActor->state < 6 &&
                        CurrentActor->motion.action != 0x513 &&
                        (CurrentActor != PlayerActor ||
                         SaveState->stock[SaveState->selected_character][slot->item] != 255)) {
                        CurrentActorRotation = CurrentActor->rotation;
                        CurrentActorMotion = &CurrentActor->motion;
                        if (CameraMode != 19 && CameraMode != 17 && !(CurrentActor->flags & 0x1000))
                            ChangeCurrentActorAction(
                                (unsigned int)((unsigned short)CurrentActor->motion.action - 0x533) < 3 ?
                                0x535 : 0x800, 1);
                        CurrentActor->inventory[slot->item]++;
                        RefreshActorItemSelection(CurrentActor);
                        if (CurrentActor == PlayerActor) {
                            NotifyItemPickup(slot->item);
                            PlayActorSound((VECTOR *)object->part.coord.coord.t, 7);
                        }
                        SetModelPartCollision(&object->part, 0);
                        RemoveItem(slot);
                    }
                }
            } else if ((flags & 0x100) && slot->item == 6) {
                slot->handler = 3;
                object->ticks = 0x100;
                ActorCollisions[object->part.rotation.pad].offset.flags |= 0x4100;
                SpawnExplosion((VECTOR *)object->part.coord.coord.t, 1);
                SetActorAlertPosition(2, (VECTOR *)object->part.coord.coord.t);
            }
        }
    }
}

void ControlFallingPickup(ItemSlot *slot)
{
    ItemObject *object = &slot->object;
    short collision;

    object->part.coord.flg = 0;
    DrawItem(slot);
    if (ActorCollisions[object->part.rotation.pad].position.pad) {
        NextModelCollision(0, 0);
        while ((collision = NextModelCollision(&object->part, -1)) >= 0) {
            if (!(ActorCollisions[collision].offset.flags & 0x2000)) {
                slot->handler = 24;
                return;
            }
        }
    }
    object->part.coord.coord.t[1] += 180;
    if (object->part.coord.coord.t[1] > object->floor_height) {
        object->part.coord.coord.t[1] = object->floor_height;
        slot->handler = 24;
    }
}
