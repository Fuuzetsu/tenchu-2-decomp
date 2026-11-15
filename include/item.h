#ifndef TENCHU2_ITEM_H
#define TENCHU2_ITEM_H

#include "actor.h"

typedef struct ItemNotification {
    short item, ticks;
} ItemNotification;

/* Reviewed object payload prefix; the remaining item state is unrecovered. */
typedef struct ItemObject {
    unsigned char unknown00[8];
    ModelPart part;
} ItemObject;

extern ItemNotification ItemNotifications[4];

int NotifyItemPickup(int item);
int ConsumeActorItem(Actor *actor);
int RefundActorItem(Actor *actor);
ItemObject *SpawnSpitProjectile(VECTOR *position, VECTOR *direction);
void *SpawnActorCaltrops(Actor *actor);
void *ThrowActorGrenade(Actor *actor, VECTOR *direction);
void *ThrowActorSmokeBomb(Actor *actor);
void *ThrowActorPoisonedRice(Actor *actor);
void *ThrowActorSleepingBomb(Actor *actor, VECTOR *direction);

#endif
