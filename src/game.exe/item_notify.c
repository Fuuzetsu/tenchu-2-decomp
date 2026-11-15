#include "item.h"

int NotifyItemPickup(int item)
{
    int index;

    for (index = 0; index < 4; index++)
    {
        if (ItemNotifications[index].item < 0)
            break;
    }
    if (index == 4)
    {
        for (index = 0; index < 3; index++)
        {
            ItemNotifications[index].item = ItemNotifications[index + 1].item;
            ItemNotifications[index].ticks = ItemNotifications[index + 1].ticks;
        }
    }
    ItemNotifications[index].item = item;
    ItemNotifications[index].ticks = 60;
    return index;
}
