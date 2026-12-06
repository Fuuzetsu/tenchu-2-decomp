#include "actor_ai.h"
#include "actor_control.h"
#include "trial_item.h"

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
        if (object->part.coord.coord.t[1] > 5000) {
            switch (slot->item) {
            case TRIAL_ITEM_DOCUMENT:
                object->part.coord.coord.t[0] = TrialItemSpawnPositions[0].vx;
                object->part.coord.coord.t[1] = TrialItemSpawnPositions[0].vy;
                object->part.coord.coord.t[2] = TrialItemSpawnPositions[0].vz;
                object->part.coord.flg = 0;
                break;
            case TRIAL_ITEM_SCROLL_1:
                object->part.coord.coord.t[0] = TrialItemSpawnPositions[1].vx;
                object->part.coord.coord.t[1] = TrialItemSpawnPositions[1].vy;
                object->part.coord.coord.t[2] = TrialItemSpawnPositions[1].vz;
                object->part.coord.flg = 0;
                break;
            case TRIAL_ITEM_SCROLL_2:
                object->part.coord.coord.t[0] = TrialItemSpawnPositions[2].vx;
                object->part.coord.coord.t[1] = TrialItemSpawnPositions[2].vy;
                object->part.coord.coord.t[2] = TrialItemSpawnPositions[2].vz;
                object->part.coord.flg = 0;
                break;
            case TRIAL_ITEM_SCROLL_3:
                object->part.coord.coord.t[0] = TrialItemSpawnPositions[3].vx;
                object->part.coord.coord.t[1] = TrialItemSpawnPositions[3].vy;
                object->part.coord.coord.t[2] = TrialItemSpawnPositions[3].vz;
                object->part.coord.flg = 0;
                break;
            }
        }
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
                        (slot->item != TRIAL_ITEM_DOCUMENT || CurrentActor == PlayerActor) &&
                        !(CurrentActor->flags & ACTOR_STATUS_MASK) && CurrentActor->state < ACTOR_STATE_JUMP &&
                        CurrentActor->motion.action != ACTOR_ACTION_WATER_JUMP_OUT) {
                        CurrentActorRotation = CurrentActor->rotation;
                        CurrentActorMotion = &CurrentActor->motion;
                        if (CameraMode != CAMERA_WAIT_RECOVERY && CameraMode != CAMERA_HOLD &&
                            !(CurrentActor->flags & ACTOR_AIRBORNE))
                            ChangeCurrentActorAction(
                                (unsigned int)((unsigned short)CurrentActor->motion.action -
                                    ACTOR_ACTION_UNDERWATER_STROKE) < 3 ?
                                ACTOR_ACTION_UNDERWATER_PICKUP : ACTOR_ACTION_PICKUP_ITEM, 1);
                        switch (slot->item) {
                        case TRIAL_ITEM_DOCUMENT:
                            TrialItemCarriers[TRIAL_CARRIER_DOCUMENT] = CurrentActor;
                            break;
                        case TRIAL_ITEM_SCROLL_1:
                            TrialItemCarriers[TRIAL_CARRIER_SCROLL_1] = CurrentActor;
                            break;
                        case TRIAL_ITEM_SCROLL_2:
                            TrialItemCarriers[TRIAL_CARRIER_SCROLL_2] = CurrentActor;
                            break;
                        case TRIAL_ITEM_SCROLL_3:
                            TrialItemCarriers[TRIAL_CARRIER_SCROLL_3] = CurrentActor;
                            break;
                        default:
                            CurrentActor->inventory[slot->item]++;
                            RefreshActorItemSelection(CurrentActor);
                            break;
                        }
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
