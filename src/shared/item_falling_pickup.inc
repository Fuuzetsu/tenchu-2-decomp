void ControlFallingPickup(ItemSlot *slot)
{
    ItemObject *object = &slot->object;
    short collision;

    object->part.coord.flg = 0;
    DrawItem(slot);
    if (ActorCollisions[object->part.rotation.pad].position.pad) {
        NextModelCollision(0, 0);
        while ((collision = NextModelCollision(&object->part, -1)) >= 0) {
            if (!(ActorCollisions[collision].offset.flags & COLLISION_BODY)) {
                slot->handler = ITEM_HANDLER_PICKUP;
                return;
            }
        }
    }
    object->part.coord.coord.t[1] += 180;
    if (object->part.coord.coord.t[1] > object->floor_height) {
        object->part.coord.coord.t[1] = object->floor_height;
        slot->handler = ITEM_HANDLER_PICKUP;
    }
}
