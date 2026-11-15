#ifndef TENCHU2_ITEM_H
#define TENCHU2_ITEM_H

#include "actor.h"

typedef struct ItemNotification {
    short item, ticks;
} ItemNotification;

extern ItemNotification ItemNotifications[4];

int NotifyItemPickup(int item);
int ConsumeActorItem(Actor *actor);
int RefundActorItem(Actor *actor);

#endif
