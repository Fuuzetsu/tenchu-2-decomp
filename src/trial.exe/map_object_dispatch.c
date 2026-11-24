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
                /* Trial burns every body contact, without the campaign actor gate. */
                actor = ActorCollisions[index].owner;
                SpawnActorBurn(actor, 0x3c000a);
                PlayActorSound(actor->position, 0x37);
            }
        }
        SetModelPartCollision(&MapFlameContact, 0);
    }
    DrawStaticMapObjects(distance);
    DrawDynamicMapObjects(distance);
    UpdateMapObjectContacts();
    UpdateMapObjectActions();
}

void FreeMapObjects(void)
{
    /* Model ownership is separate in trial; these three pointers remain stored. */
    vfree(MapStaticObjects);
    vfree(MapDynamicObjects);
    vfree(MapObjectActions);
}
