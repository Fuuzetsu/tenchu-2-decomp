#include "actor_ai.h"
#include "actor_control.h"
#include "camera.h"
#include "item.h"

int abs(int value);

void *ThrowActorPoisonedRice(Actor *actor)
{
    VECTOR sideways;
    VECTOR *position;
    ItemSlot *slot;
    ItemObject *object;
    int height, collision;

    slot = AllocateItem();
    slot->item = ITEM_POISONED_RICE;
    slot->handler = ITEM_HANDLER_POISONED_RICE;
    RegisterItem(slot);
    object = &slot->object;
    object->owner = actor;
    object->part.coord.coord = IdentityMatrix;
    if ((unsigned int)((unsigned short)actor->motion.action - ACTOR_ACTION_WALL_ITEM_LEFT) < 2) {
        setVector(&sideways, CameraReferenceView.vrx - CameraReferenceView.vpx,
            0, CameraReferenceView.vrz - CameraReferenceView.vpz);
        if (actor->motion.action == ACTOR_ACTION_WALL_ITEM_LEFT) {
            position = GetModelWorldPoint(&actor->model->parts[5].coord, 0);
            sideways.vx -= sideways.vz >> 2;
            sideways.vz += sideways.vx >> 2;
        } else {
            position = GetModelWorldPoint(&actor->model->parts[11].coord, 0);
            sideways.vx += sideways.vz >> 2;
            sideways.vz -= sideways.vx >> 2;
        }
        *(VECTOR *)object->part.coord.coord.t = *position;
        object->part.coord.coord.t[0] += position->vx - actor->position->vx;
        object->part.coord.coord.t[2] += position->vz - actor->position->vz;
        VectorNormal(&sideways, &object->velocity);
        object->state = 200;
        if (GetTerrainHeight(object->part.coord.coord.t[0],
                object->part.coord.coord.t[1], object->part.coord.coord.t[2], TERRAIN_HEIGHT_UNCACHED) == TERRAIN_MISSING)
            *(VECTOR *)object->part.coord.coord.t = *actor->position;
    } else {
        position = GetModelWorldPoint(&actor->model->parts[11].coord, 0);
        GetMoveVector(&object->velocity, 1, 0, actor->rotation->vy);
        object->state = 200;
        *(VECTOR *)object->part.coord.coord.t = *position;
        height = GetTerrainHeight(object->part.coord.coord.t[0],
            object->part.coord.coord.t[1] - 500, object->part.coord.coord.t[2], TERRAIN_HEIGHT_UNCACHED);
        if (height == TERRAIN_MISSING)
            *(VECTOR *)object->part.coord.coord.t = *actor->position;
        else {
            object->floor_height = height;
            object->part.coord.coord.t[1] = height;
        }
    }
    object->part.rotation.vy = actor->rotation->vy;
    UpdateModelPart(&object->part);
    object->part.rotation.pad = -1;
    collision = SetModelPartCollision(&object->part, 1);
    setVector(&ActorCollisions[collision].size, 400, 400, 400);
    ActorCollisions[collision].owner = actor;
    ActorCollisions[collision].offset.flags = COLLISION_WEAPON | COLLISION_OBJECT | OBJECT_HIT_POISONED_RICE;
    return object;
}

Actor *FindRiceTarget(Actor *owner, VECTOR *position)
{
    VECTOR delta;
    SVECTOR direction;
    Actor *actor, *nearest = 0;
    int i, distance, best = 0x7fffffff;

    for (i = 0; i < ActorCount; i++) {
        actor = Actors[i];
        if (actor != owner && !(actor->flags & ACTOR_SUSPENDED) &&
            actor->state != ACTOR_STATE_HURT && actor->state != ACTOR_STATE_DEATH) {
            setVector(&delta, actor->position->vx - position->vx,
                actor->position->vy - position->vy, actor->position->vz - position->vz);
            if (abs(delta.vy) <= 4000 && abs(delta.vx) <= 8000 && abs(delta.vz) <= 8000) {
                distance = VectorNormalS(&delta, &direction);
                if (!TraverseTerrainRay(position, &direction, 0) && distance < best) {
                    best = distance;
                    nearest = actor;
                }
            }
        }
    }
    return nearest;
}

void ControlPoisonedRice(ItemSlot *slot)
{
    ItemObject *object = &slot->object;
    Actor *target;
    int result, collision;
    unsigned short flags;

    object->part.coord.coord.t[1] -= 150;
    result = UpdateItemScaledMotion(object);
    if (result < 0) {
        SetModelPartCollision(&object->part, 0);
        RemoveItem(slot);
        return;
    }
    object->part.coord.coord.t[1] += 150;
    if (object->state > 0) {
        object->part.rotation.vx += 341;
        UpdateModelPart(&object->part);
    }
    if (object->part.coord.coord.t[1] >= object->floor_height) {
        object->state -= (object->part.coord.coord.t[1] - object->floor_height) >> 5;
        object->part.coord.coord.t[1] = object->floor_height;
        if (object->state <= 0 || (object->state -= 4) <= 0) {
            object->state = 0;
            ActorCollisions[object->part.rotation.pad].owner = 0;
        }
    } else {
        object->velocity.pad += 16;
    }
    if ((GameTick & 15) == (((unsigned int)object >> 2) & 15)) {
        target = object->target.actor;
        if (!target) {
            result = GetTerrainHeight(object->part.coord.coord.t[0],
                object->part.coord.coord.t[1], object->part.coord.coord.t[2], TERRAIN_HEIGHT_UNCACHED);
            if (result != TERRAIN_MISSING && !(TerrainCurrentNode->material & TERRAIN_WATER)) {
                target = FindRiceTarget(object->owner, (VECTOR *)object->part.coord.coord.t);
                object->target.actor = target;
                if (target && target->state != ACTOR_STATE_DEATH && !(target->flags & ACTOR_AWARENESS_MASK))
                    SetActorBait(target, (VECTOR *)object->part.coord.coord.t);
            }
        } else if (target->state == ACTOR_STATE_DEATH || (target->flags & ACTOR_AWARENESS_MASK)) {
            RestoreActorIdleThinking(target);
            object->target.actor = 0;
        }
    }
    object->part.coord.flg = 0;
    DrawItem(slot);
    if (ActorCollisions[object->part.rotation.pad].position.pad) {
        NextModelCollision(0, 0);
        while ((collision = (short)NextModelCollision(&object->part, -1)) >= 0) {
            flags = ActorCollisions[collision].offset.flags;
            if (flags & COLLISION_BODY) {
                if (object->target.actor)
                    RestoreActorIdleThinking(object->target.actor);
                CurrentActor = ActorCollisions[collision].owner;
                if (!(CurrentActor->flags & ACTOR_STATUS_MASK) && CurrentActor->state < ACTOR_STATE_JUMP &&
                    CurrentActor->motion.action != ACTOR_ACTION_WATER_JUMP_OUT &&
                    (!(CurrentActor->flags & ACTOR_AWARENESS_MASK) || CurrentActor == object->owner)) {
                    CurrentActorRotation = CurrentActor->rotation;
                    CurrentActorMotion = &CurrentActor->motion;
                    if (!(CurrentActor->flags & ACTOR_AIRBORNE) &&
                        (unsigned int)(CurrentActor->kind - 0x72) > 3)
                        ChangeCurrentActorAction((CurrentActor->kind & 0xf8) == 0x78 ?
                            ACTOR_ACTION_QUADRUPED_RICE_PICKUP :
                            (unsigned int)((unsigned short)CurrentActor->motion.action -
                                ACTOR_ACTION_UNDERWATER_STROKE) < 3 ?
                            ACTOR_ACTION_UNDERWATER_PICKUP : ACTOR_ACTION_PICKUP_ITEM, 1);
                    if (CurrentActor != object->owner) {
                        CurrentActor->flags |= CurrentMap == GAME_MAP_LABOR_SHORTAGE ?
                            ACTOR_BURNING : ACTOR_POISONED;
                    } else {
                        CurrentActor->inventory[slot->item]++;
                        NotifyItemPickup(slot->item);
                        RefreshActorItemSelection(CurrentActor);
                        PlayActorSound((VECTOR *)object->part.coord.coord.t, 7);
                    }
                    SetModelPartCollision(&object->part, 0);
                    RemoveItem(slot);
                } else {
                    object->state = 0;
                }
            } else if (!(flags & COLLISION_NON_SOLID)) {
                object->state = 0;
            }
        }
    }
}
