#include "item.h"

void *UseActorTeleport(Actor *actor)
{
    ItemSlot *slot;
    ItemObject *object;
    VECTOR *position;

    slot = AllocateItem();
    slot->item = ITEM_TELEPORT;
    slot->handler = ITEM_HANDLER_TELEPORT;
    RegisterItem(slot);
    object = &slot->object;
    position = GetModelWorldPoint(&actor->model->parts[1].coord, 0);
    object->part.coord.coord = IdentityMatrix;
    *(VECTOR *)object->part.coord.coord.t = *position;
    object->part.coord.coord.t[1] = actor->foot_points[0].vy;
    object->owner = actor;
    object->target.actor = FindTeleportTarget(actor, 16000);
    if (object->target.actor)
        SpawnActorPaper(PlayerActor, PAPER_EFFECT_BURST);
    else {
        SpawnActorPaper(PlayerActor, PAPER_EFFECT_SCATTERED);
        object->target.actor = 0;
    }
    return object;
}
