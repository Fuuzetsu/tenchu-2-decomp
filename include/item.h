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
void *SpawnActorCaltrops(Actor *actor);
void *ThrowActorGrenade(Actor *actor, VECTOR *direction);
void *ThrowActorSmokeBomb(Actor *actor);
void *ThrowActorPoisonedRice(Actor *actor);
void *ThrowActorSleepingBomb(Actor *actor, VECTOR *direction);

#endif
