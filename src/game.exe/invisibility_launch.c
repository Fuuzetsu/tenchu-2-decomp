#include "actor_control.h"
#include "item.h"

void *UseActorInvisibility(Actor *actor)
{
    VECTOR *position;
    ItemSlot *slot;
    ItemObject *object;

    position = GetModelWorldPoint(&actor->model->parts[1].coord, 0);
    if (ConcealmentMode)
        return 0;
    slot = AllocateItem();
    slot->item = ITEM_INVISIBILITY;
    slot->handler = ITEM_HANDLER_INVISIBILITY;
    RegisterItem(slot);
    object = &slot->object;
    *(VECTOR *)object->part.coord.coord.t = *position;
    object->owner = actor;
    object->target.model = actor->model;
    object->trail = CreateWeaponTrail();
    ConcealmentMode = CONCEALMENT_CASTING;
    return object;
}
