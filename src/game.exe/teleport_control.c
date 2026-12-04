#include "camera.h"
#include "item.h"

void ControlTeleport(ItemSlot *slot)
{
    VECTOR direction;
    ItemObject *object = &slot->object;
    VECTOR *position;

    if (object->target.actor) {
        if (object->owner->flags & ACTOR_ATTACK_CONTACT) {
            RemoveItem(slot);
            return;
        }
        if (++object->ticks != 96)
            return;
        GetMoveVector(&direction, 1, 0, object->target.actor->rotation->vy);
        position = object->target.actor->position;
        if (GetTerrainHeight(position->vx - (direction.vx >> 2),
                position->vy - (direction.vy >> 2),
                position->vz - (direction.vz >> 2), TERRAIN_HEIGHT_SURFACE) != TERRAIN_MISSING) {
            object->owner->position->vx =
                object->target.actor->position->vx - (direction.vx >> 2);
            object->owner->position->vy =
                object->target.actor->position->vy - (direction.vy >> 2);
            object->owner->position->vz =
                object->target.actor->position->vz - (direction.vz >> 2);
            CameraMode = CAMERA_REVERSE;
            object->owner->rotation->vy = object->target.actor->rotation->vy;
        }
    }
    RemoveItem(slot);
}
