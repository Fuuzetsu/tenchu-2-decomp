#include "item.h"

void ShowHeldActorItem(int item)
{
    HeldItemModel = ItemModels[item];
}

void HideHeldActorItem(void)
{
    HeldItemModel = 0;
}
