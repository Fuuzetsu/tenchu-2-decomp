#include "actor_ai.h"
#include "actor_control.h"
#include "item.h"
#include "save_state.h"

#include "../shared/item_thrown_pickup.inc"

void ControlItemPickup(ItemSlot *slot)
{
    ItemObject *object = &slot->object;
    int height;
    short collision;
    unsigned short flags;

    height = GetTerrainHeight(object->part.coord.coord.t[0],
        object->part.coord.coord.t[1] - 300, object->part.coord.coord.t[2], TERRAIN_HEIGHT_UNCACHED);
    if (height != TERRAIN_MISSING) {
        object->floor_height = height;
        if (height != object->part.coord.coord.t[1])
            slot->handler = ITEM_HANDLER_FALLING_PICKUP;
    }
    DrawItem(slot);
    if (ActorCollisions[object->part.rotation.pad].position.pad) {
        NextModelCollision(0, 0);
        while ((collision = NextModelCollision(&object->part, -1)) >= 0) {
            flags = ActorCollisions[collision].offset.flags;
            if (flags & COLLISION_BODY) {
                if (!(ActorCollisions[object->part.rotation.pad].offset.flags & COLLISION_WEAPON) ||
                    object->owner == ActorCollisions[collision].owner) {
                    CurrentActor = ActorCollisions[collision].owner;
                    if ((CurrentActor->kind & ACTOR_KIND_GROUP_MASK) != ACTOR_KIND_GROUP_ANIMAL &&
                        CurrentActor->kind != ACTOR_KIND_TIGER && CurrentActor->kind != ACTOR_KIND_NINJA_DOG &&
                        !(CurrentActor->flags & ACTOR_STATUS_MASK) && CurrentActor->state < ACTOR_STATE_JUMP &&
                        CurrentActor->motion.action != ACTOR_ACTION_WATER_JUMP_OUT &&
                        (CurrentActor != PlayerActor ||
                         SaveState->stock[SaveState->selected_character][slot->item] != 255)) {
                        CurrentActorRotation = CurrentActor->rotation;
                        CurrentActorMotion = &CurrentActor->motion;
                        if (CameraMode != CAMERA_WAIT_RECOVERY && CameraMode != CAMERA_HOLD &&
                            !(CurrentActor->flags & ACTOR_AIRBORNE))
                            ChangeCurrentActorAction(
                                (unsigned int)((unsigned short)CurrentActor->motion.action -
                                    ACTOR_ACTION_UNDERWATER_STROKE) < 3 ?
                                ACTOR_ACTION_UNDERWATER_PICKUP : ACTOR_ACTION_PICKUP_ITEM, 1);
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
            } else if ((flags & COLLISION_BLAST) && slot->item == ITEM_GRENADE) {
                slot->handler = ITEM_HANDLER_GRENADE;
                object->ticks = GRENADE_BLAST_START;
                ActorCollisions[object->part.rotation.pad].offset.flags |= COLLISION_WEAPON | COLLISION_BLAST;
                SpawnExplosion((VECTOR *)object->part.coord.coord.t, EXPLOSION_SMALL);
                SetActorAlertPosition(ACTOR_ALERT_THREE_QUARTER_DURATION,
                    (VECTOR *)object->part.coord.coord.t);
            }
        }
    }
}

#include "../shared/item_falling_pickup.inc"
