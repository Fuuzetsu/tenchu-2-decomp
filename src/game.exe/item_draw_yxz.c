#include "item.h"
#include "model_draw.h"

int DrawItemYXZ(ItemSlot *slot)
{
    ItemModels[slot->item]->parts[0].rotation = slot->object.model_rotation;
    ItemModels[slot->item]->root = slot->object.part;
    ItemModels[slot->item]->root.coord.flg = 0;
    UpdateModelPart(&ItemModels[slot->item]->parts[0]);
    ModelDrawMode = MODEL_DRAW_FADED;
    DrawModelInstance(ItemModels[slot->item]);
    return 0;
}
