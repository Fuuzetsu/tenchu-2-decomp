void ControlThrownPickup(ItemSlot *slot)
{
    ItemObject *object = &slot->object;
    int result;
    short collision;
    unsigned short flags;

    result = UpdateItemMotion(object);
    if (result < 0) {
        SetModelPartCollision(&object->part, 0);
        RemoveItem(slot);
    } else {
        if (result) {
            ActorCollisions[object->part.rotation.pad].owner = 0;
            slot->handler = ITEM_HANDLER_PICKUP;
            object->ticks = 0;
        }
        object->part.coord.flg = 0;
        DrawItem(slot);
        if (ActorCollisions[object->part.rotation.pad].position.pad) {
            NextModelCollision(0, 0);
            while ((collision = NextModelCollision(&object->part, -1)) >= 0) {
                flags = ActorCollisions[collision].offset.flags;
                if (!(flags & COLLISION_NON_SOLID)) {
                    if (!(flags & COLLISION_BODY))
                        object->state = 0;
                }
            }
        }
    }
}

