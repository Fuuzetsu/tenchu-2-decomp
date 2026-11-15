#ifndef TENCHU2_ITEM_H
#define TENCHU2_ITEM_H

typedef struct ItemNotification {
    short item, ticks;
} ItemNotification;

extern ItemNotification ItemNotifications[4];

int NotifyItemPickup(int item);

#endif
