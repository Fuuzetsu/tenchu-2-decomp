#include "actor_control.h"
#include "item.h"

void *LaunchActorGrapple(Actor *actor, VECTOR *direction)
{
    VECTOR along, up;
    VECTOR *position;
    ItemSlot *slot;
    ItemObject *object;
    int angle, sine, cosine, drop;

    position = GetModelWorldPoint(&actor->model->parts[1].coord, 0);
    if (ActiveGrapple)
        return ActiveGrapple;
    if (direction->vy >= 0 || direction->pad < 0 || ItemAimPosition.pad == 0) {
        PlayActorSound(position, ACTOR_SOUND_ITEM_UNAVAILABLE);
        return 0;
    }
    slot = AllocateItem();
    object = &slot->object;
    ActiveGrapple = object;
    slot->item = ITEM_GRAPPLE;
    slot->handler = ITEM_HANDLER_GRAPPLE;
    RegisterItem(slot);
    object->part.coord.coord = IdentityMatrix;
    *(VECTOR *)object->part.coord.coord.t = *position;
    GrappleTicks = ItemAimPosition.pad / GRAPPLE_FLIGHT_SPEED;
    drop = GrappleTicks * GrappleTicks * 16;
    along = *direction;
    along.vy -= drop >> 3;
    VectorNormal(&along, &along);
    ItemAimTicks++;
    angle = (ItemAimTicks * 2) & 127;
    GrappleTicks += (GrappleTicks * angle) >> 10;
    if (ItemAimTicks & 1)
        angle = -angle;
    sine = rsin(angle);
    cosine = rcos(angle);
    along.vx = (along.vx * cosine - along.vz * sine) >> 12;
    /* The Z update deliberately uses the already rotated X component. */
    along.vz = (along.vx * sine + along.vz * cosine) >> 12;
    VectorNormal(&along, &object->velocity);
    object->velocity.pad = 4;
    object->owner = actor;
    if (object->velocity.vx == 0 && object->velocity.vz == 0) {
        setVector(&up, 0, 0, -object->velocity.vy);
    } else {
        setVector(&up, 0, -4096, 0);
    }
    OuterProduct12(&up, &object->velocity, &along);
    VectorNormal(&along, &along);
    OuterProduct12(&object->velocity, &along, &up);
    VectorNormal(&up, &up);
    object->part.coord.coord.m[0][0] = -along.vx;
    object->part.coord.coord.m[1][0] = -along.vy;
    object->part.coord.coord.m[2][0] = -along.vz;
    object->part.coord.coord.m[0][1] = -up.vx;
    object->part.coord.coord.m[1][1] = -up.vy;
    object->part.coord.coord.m[2][1] = -up.vz;
    object->part.coord.coord.m[0][2] = -object->velocity.vx;
    object->part.coord.coord.m[1][2] = -object->velocity.vy;
    object->part.coord.coord.m[2][2] = -object->velocity.vz;
    object->state = GRAPPLE_FLIGHT_SPEED;
    GrapplePosition = *GetModelWorldPoint(&actor->model->parts[1].coord, 0);
    GrapplePointCount = 0;
    return object;
}

int GetGrappleStatus(void)
{
    if (!ActiveGrapple)
        return GRAPPLE_ABSENT;
    return ActiveGrapple->ticks;
}

int ReleaseGrapple(void)
{
    if (!ActiveGrapple)
        return GRAPPLE_ABSENT;
    return ActiveGrapple->ticks = GRAPPLE_RELEASED;
}

VECTOR *GetGrapplePosition(void)
{
    return &GrapplePosition;
}
