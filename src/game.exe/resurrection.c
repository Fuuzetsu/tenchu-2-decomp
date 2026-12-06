#include "actor_damage.h"
#include "screen_effect.h"
#include "audio.h"
#include "camera.h"
#include "item.h"
#include "map_model.h"

int rand(void);
int abs(int value);

void *ResurrectActor(Actor *actor, Actor *attacker)
{
    ItemSlot *slot;
    ItemObject *object;
    ModelInstance *model;
    ModelFace *face;
    unsigned int nearest_distance = -1, distance;
    int nearest;
    int i, x, z;

    slot = AllocateItem();
    nearest = -1;
    object = &slot->object;
    if (actor->health < actor->max_health)
        actor->health = actor->max_health;
    actor->flags &= ~ACTOR_STATUS_MASK;
    for (i = 0; i < ITEM_RICE_MARKER_COUNT; i++) {
        if (ItemMarkerPositions[i]) {
            x = (ItemMarkerPositions[i]->vx - actor->position->vx) >> 8;
            z = (ItemMarkerPositions[i]->vz - actor->position->vz) >> 8;
            distance = x * x + z * z;
            if (distance < nearest_distance) {
                nearest_distance = distance;
                nearest = i;
            }
        }
    }
    slot->item = ITEM_RESURRECTION;
    slot->handler = ITEM_HANDLER_RESURRECTION;
    RegisterItem(slot);
    object->part.coord.coord = IdentityMatrix;
    *(VECTOR *)object->part.coord.coord.t = *actor->position;
    object->part.coord.coord.t[1] -= 600;
    object->part.rotation.vy = actor->rotation->vy;
    UpdateModelPart(&object->part);
    object->velocity.vy = -8;
    object->owner = actor;
    object->target.actor = attacker;
    object->ticks = 0;
    MapAlternateLayout = 1;
    if (nearest < 0) {
        setVector(&ResurrectionPosition, object->owner->home.vx,
            object->owner->home.vy, object->owner->home.vz);
    } else {
        setVector(&ResurrectionPosition, ItemMarkerPositions[nearest]->vx,
            ItemMarkerPositions[nearest]->vy, ItemMarkerPositions[nearest]->vz);
    }
    setVector(object->owner->position, ResurrectionPosition.vx,
        ResurrectionPosition.vy, ResurrectionPosition.vz);
    setVector(&object->owner->previous, ResurrectionPosition.vx,
        ResurrectionPosition.vy, ResurrectionPosition.vz);
    if (rand() & 1) {
        object->part.rotation.vz = 341;
        object->state = 45;
    } else {
        object->part.rotation.vz = -341;
        object->state = -45;
    }
    UpdateModelPart(&object->part);
    PlayActorSound((VECTOR *)object->part.coord.coord.t, 52);
    CameraMode = CAMERA_FREEZE;
    object->floor_height = GetTerrainHeight(object->part.coord.coord.t[0],
        object->part.coord.coord.t[1], object->part.coord.coord.t[2], TERRAIN_HEIGHT_SURFACE);
    if (object->floor_height == TERRAIN_MISSING)
        object->floor_height = object->part.coord.coord.t[1];
    model = actor->model;
    face = model->header->faces;
    for (i = 0; i < model->header->face_count; i++)
        face[i].texture_page |= MODEL_FACE_BLEND_MASK;
    ConcealmentMode = CONCEALMENT_RESURRECTING;
    CurrentActorRotation = PlayerActor->rotation;
    CurrentActor = PlayerActor;
    CurrentActorMotion = &PlayerActor->motion;
    ChangeCurrentActorAction(ACTOR_ACTION_NORMAL_IDLE, 1);
    return object;
}

void ControlResurrection(ItemSlot *slot)
{
    VECTOR position;
    ItemObject *object = &slot->object;
    ModelInstance *model;
    ModelFace *face;
    int i;

    if (object->ticks >= 0) {
        if (object->owner->health < (object->owner->max_health >> 1))
            object->owner->health = object->owner->max_health >> 1;
        setVector(object->owner->position, ResurrectionPosition.vx,
            ResurrectionPosition.vy, ResurrectionPosition.vz);
        if (object->target.actor && (ResurrectionVoiceTicks++ & 15) == 15)
            if (!(rand() & 3))
                PlayActorVoiceRelativeTo(object->target.actor,
                    (VECTOR *)object->part.coord.coord.t, 9);
        object->ticks++;
        if (object->part.coord.coord.t[1] < object->floor_height - 60) {
            object->part.coord.coord.t[1] += 60;
            UpdateModelPart(&object->part);
        } else {
            object->part.coord.coord.t[1] = object->floor_height;
            if (abs(object->part.rotation.vz) < 796) {
                object->part.rotation.vz += (short)object->state;
                UpdateModelPart(&object->part);
            }
        }
        if (object->ticks >= 109) {
            object->ticks = -1;
            model = object->owner->model;
            MapAlternateLayout = 0;
            CameraSnap = CAMERA_SNAP;
            CameraMode = CAMERA_NORMAL;
            ResurrectionReturnTicks = 0;
            face = model->header->faces;
            for (i = 0; i < model->header->face_count; i++)
                face[i].texture_page &= 0xff9f;
            DrawPatternedScreenBlend(255, SCREEN_BLEND_UNIFORM, 1, 4);
        } else if (object->ticks >= 46) {
            DrawPatternedScreenBlend(((unsigned short)object->ticks - 45) * 4,
                                    SCREEN_BLEND_UNIFORM, 1, 4);
        } else if (object->ticks == 15) {
            position = *(VECTOR *)object->part.coord.coord.t;
            position.vy -= 500;
            SpawnDispersingSmoke(&position, &object->velocity, DISPERSING_SMOKE_GRAY);
        }
    } else {
        if (MissionStats->objective == MISSION_OBJECTIVE_WEAKEN ||
            MissionStats->objective == MISSION_OBJECTIVE_DEFEAT ||
            (!MapStreamingBusy && XaPlaybackState == XA_STOPPED))
            ResurrectionReturnTicks++;
        if (ResurrectionReturnTicks < 15) {
            DrawPatternedScreenBlend(255, SCREEN_BLEND_UNIFORM, 1, 4);
            if (object->target.actor && (ResurrectionVoiceTicks++ & 15) == 15)
                if (!(rand() & 3))
                    PlayActorVoiceRelativeTo(object->target.actor,
                        (VECTOR *)object->part.coord.coord.t, 9);
            setVector(object->owner->position, ResurrectionPosition.vx,
                ResurrectionPosition.vy, ResurrectionPosition.vz);
        } else {
            DrawPatternedScreenBlend((unsigned short)object->ticks * 4 + 255,
                                    SCREEN_BLEND_UNIFORM, 1, 4);
            if (object->ticks < -63) {
                ConcealmentMode = CONCEALMENT_NONE;
                RemoveItem(slot);
                ResurrectionVoiceTicks = 0;
            }
            object->ticks -= 2;
        }
    }
    object->part.coord.flg = 0;
    DrawItem(slot);
}
