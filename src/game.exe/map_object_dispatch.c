#include "actor_damage.h"
#include "map_object.h"
#include "memory.h"

void DrawMapObjects(int distance)
{
    short index;
    Actor *actor;

    if (MapFlameContact.rotation.pad != -1) {
        PreviousMapFlameCollision = MapFlameContact.rotation.pad;
        NextModelCollision(0, 0);
        while ((index = NextModelCollision(&MapFlameContact, -1)) >= 0) {
            if (ActorCollisions[index].offset.flags & COLLISION_BODY) {
                actor = ActorCollisions[index].owner;
                if (actor->kind < 3 || (actor->flags & ACTOR_WEAPON_DRAWN)) {
                    SpawnActorBurn(actor, 0x3c000a);
                    PlayActorSound(actor->position, 0x37);
                }
            }
        }
        SetModelPartCollision(&MapFlameContact, 0);
    }
    DrawStaticMapObjects(distance);
    DrawDynamicMapObjects(distance);
}

void FreeMapObjects(void)
{
    short i;

    for (i = 0; i < MapObjectModelCount; i++)
        FreeModelInstance(MapObjectModels[i]);
    vfree(MapObjectModels);
    vfree(MapStaticObjects);
    vfree(MapDynamicObjects);
    vfree(MapObjectActions);
}
