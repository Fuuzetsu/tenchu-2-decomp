#include "actor_control.h"
#include "effect.h"
#include "item.h"
#include "model_draw.h"

void *memset(void *buffer, int value, unsigned int size);

void ControlGrapple(ItemSlot *slot)
{
    SVECTOR zero;
    GrappleScreenPoint screen;
    VECTOR direction;
    ScreenPoint hand;
    ItemObject *object = &slot->object;
    int count;

    if (object->ticks == 0) {
        if (object->state == 0) {
            memset(&zero, 0, sizeof(zero));
            SetEffectTransform(GetModelWorldPoint(&PlayerActor->model->parts[11].coord, 0), 0);
            RotTransPers(&zero, (long *)&hand, 0, 0);
            for (count = 0; count < GrapplePointCount - 1; count++) {
                direction.vx = hand.x + (GrapplePoints[GrapplePointCount - 1].x - hand.x) * count / GrapplePointCount;
                direction.vy = hand.y + (GrapplePoints[GrapplePointCount - 1].y - hand.y) * count / GrapplePointCount;
                GrapplePoints[count].x = (GrapplePoints[count].x * 3 + direction.vx) >> 2;
                GrapplePoints[count].y = (GrapplePoints[count].y * 3 + direction.vy) >> 2;
            }
            UpdateGrappleTrail(0);
            if (GrappleTicks-- <= 0) {
                object->ticks++;
                setVector(&GrapplePullDirection,
                    object->part.coord.coord.t[0] - GrapplePosition.vx,
                    object->part.coord.coord.t[1] - GrapplePosition.vy,
                    object->part.coord.coord.t[2] - GrapplePosition.vz);
                GrapplePullDirection.pad = SquareRoot0(VectorNormal(&GrapplePullDirection, &GrapplePullDirection));
                if (GrapplePullDirection.vy > 0)
                    object->ticks++;
            }
        } else {
            setVector(&direction,
                ItemAimPosition.vx - object->part.coord.coord.t[0],
                ItemAimPosition.vy - object->part.coord.coord.t[1],
                ItemAimPosition.vz - object->part.coord.coord.t[2]);
            VectorNormal(&direction, &direction);
            count = GrappleTicks;
            setVector(&object->velocity,
                (object->velocity.vx * count + direction.vx) >> 4,
                (object->velocity.vy * count + direction.vy) >> 4,
                (object->velocity.vz * count + direction.vz) >> 4);
            VectorNormal(&object->velocity, &object->velocity);
            GrappleTicks--;
            object->part.coord.coord.t[0] += (object->velocity.vx * object->state) >> 12;
            object->part.coord.coord.t[1] += (object->velocity.vy * object->state) >> 12;
            object->part.coord.coord.t[2] += (object->velocity.vz * object->state) >> 12;
            if (GrappleTicks < 0) {
                setVector((VECTOR *)object->part.coord.coord.t, ItemAimPosition.vx, ItemAimPosition.vy, ItemAimPosition.vz);
                object->state = 0;
                SpawnImpactParticles((VECTOR *)object->part.coord.coord.t, &direction);
                PlayActorSound((VECTOR *)object->part.coord.coord.t, 49);
                GrappleTicks = 4;
            }
            SetEffectTransform((VECTOR *)object->part.coord.coord.t, 0);
            memset(&zero, 0, sizeof(zero));
            screen.depth = RotTransPers(&zero, (long *)&screen, 0, 0) >> 2;
            if (UpdateGrappleTrail(&screen) >= 63)
                object->ticks = 2;
        }
    } else if (object->ticks == 1) {
        DrawGrappleRope(object);
        GrapplePosition.vx += (GrapplePullDirection.vx * 400) >> 12;
        GrapplePosition.vy += (GrapplePullDirection.vy * 400) >> 12;
        GrapplePosition.vz += (GrapplePullDirection.vz * 400) >> 12;
        GrapplePullDirection.pad -= 400;
        if (GrapplePullDirection.pad <= 0)
            object->ticks++;
    } else {
        ActiveGrapple = 0;
        RemoveItem(slot);
        return;
    }
    object->part.coord.flg = 0;
    DrawItem(slot);
}
