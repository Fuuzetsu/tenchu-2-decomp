#include "trial_item.h"

int rand(void);

ItemObject *PlaceItemPickup(VECTOR *position, int item)
{
    ItemSlot *slot;
    ItemObject *object;
    int collision;

    slot = AllocateItem();
    slot->item = item;
    slot->handler = ITEM_HANDLER_PICKUP;
    RegisterItem(slot);
    object = &slot->object;
    object->part.coord.coord = IdentityMatrix;
    *(VECTOR *)object->part.coord.coord.t = *position;
    object->part.rotation.pad = -1;
    collision = SetModelPartCollision(&object->part, 1);
    setVector(&ActorCollisions[collision].size, 400, 400, 400);
    ActorCollisions[collision].owner = 0;
    ActorCollisions[collision].offset.flags = item | COLLISION_OBJECT | COLLISION_NON_SOLID;
    switch (item) {
    case TRIAL_ITEM_DOCUMENT:
        TrialItemSpawnPositions[0] = *(VECTOR *)object->part.coord.coord.t;
        break;
    case TRIAL_ITEM_SCROLL_1:
        TrialItemSpawnPositions[1] = *(VECTOR *)object->part.coord.coord.t;
        break;
    case TRIAL_ITEM_SCROLL_2:
        TrialItemSpawnPositions[2] = *(VECTOR *)object->part.coord.coord.t;
        break;
    case TRIAL_ITEM_SCROLL_3:
        TrialItemSpawnPositions[3] = *(VECTOR *)object->part.coord.coord.t;
        break;
    }
    return object;
}

void DropActorTrialItems(Actor *actor)
{
    int i;

    for (i = 0; i < TRIAL_OBJECTIVE_ITEM_COUNT; i++) {
        if (TrialItemCarriers[i] == actor) {
            DropHeldActorItem(actor, 0, TrialCarrierItemKinds[i]);
            TrialItemCarriers[i] = 0;
        }
    }
}

#include "../shared/item_drop.inc"
