#include "item.h"
#include "hud.h"

int NotifyItemPickup(int item)
{
    int index;

    for (index = 0; index < ITEM_NOTIFICATION_COUNT; index++)
    {
        if (ItemNotifications[index].item < 0)
            break;
    }
    if (index == ITEM_NOTIFICATION_COUNT)
    {
        for (index = 0; index < ITEM_NOTIFICATION_COUNT - 1; index++)
        {
            ItemNotifications[index].item = ItemNotifications[index + 1].item;
            ItemNotifications[index].ticks = ItemNotifications[index + 1].ticks;
        }
    }
    ItemNotifications[index].item = item;
    ItemNotifications[index].ticks = ITEM_NOTIFICATION_LIFETIME;
    return index;
}

int DrawPickupNotifications(void)
{
    short x = 128, y = 58;
    int i, j;

    for (i = 0; i < ITEM_NOTIFICATION_COUNT; i++) {
        if (ItemNotifications[i].item >= 0) {
            if (ItemNotifications[i].ticks & ITEM_NOTIFICATION_BLINK_BIT) {
                ItemIcons[ItemNotifications[i].item].x = x;
                ItemIcons[ItemNotifications[i].item].y = y;
                DrawSprite(&ItemIcons[ItemNotifications[i].item], 1);
            }
            x -= 24;
            ItemNotifications[i].ticks--;
        }
    }
    for (i = 0; i < ITEM_NOTIFICATION_COUNT; i++) {
        if (ItemNotifications[0].item < 0 || ItemNotifications[0].ticks != 0)
            break;
        for (j = 0; j < ITEM_NOTIFICATION_COUNT - 1; j++) {
            ItemNotifications[j].item = ItemNotifications[j + 1].item;
            ItemNotifications[j].ticks = ItemNotifications[j + 1].ticks;
        }
        ItemNotifications[j].item = -1;
    }
    return 0;
}
