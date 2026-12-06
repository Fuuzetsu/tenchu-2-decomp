#include "actor_ai.h"
#include "item.h"

void ControlGun(ItemSlot *slot)
{
    VECTOR direction;
    ItemObject *object = &slot->object;
    int result;

    object->part.coord.flg = 0;
    if (object->ticks++ > 1) {
        if (ActorCollisions[object->part.rotation.pad].position.pad) {
            NextModelCollision(0, 0);
            while ((result = (short)NextModelCollision(&object->part, -1)) >= 0) {
                if (ActorCollisions[result].offset.flags & COLLISION_BODY)
                    PlayActorSound((VECTOR *)object->part.coord.coord.t, ACTOR_SOUND_PROJECTILE_BODY_HIT);
            }
        } else {
            if (object->state) {
                result = GetTerrainHeight(object->part.coord.coord.t[0],
                    object->part.coord.coord.t[1], object->part.coord.coord.t[2], TERRAIN_HEIGHT_SURFACE);
                if (result != TERRAIN_MISSING)
                    object->part.coord.coord.t[1] = result;
            }
            setVector(&direction, -object->velocity.vx, object->velocity.vy, -object->velocity.vz);
            SpawnImpactParticles((VECTOR *)object->part.coord.coord.t, &direction);
            PlayActorSound((VECTOR *)object->part.coord.coord.t, ACTOR_SOUND_GUN_IMPACT);
            SetActorAlertPosition(ACTOR_ALERT_HALF_DURATION, (VECTOR *)object->part.coord.coord.t);
        }
        SetModelPartCollision(&object->part, 0);
        RemoveItem(slot);
    }
}
