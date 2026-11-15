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
extern VECTOR ItemAim;

int NotifyItemPickup(int item);
int ConsumeActorItem(Actor *actor);
int RefundActorItem(Actor *actor);
void ControlCurrentActorItem(void);
void ShowHeldActorItem(int item);
void *ThrowActorShuriken(Actor *actor, VECTOR *direction);
void *ThrowActorKunai(Actor *actor, VECTOR *direction);
void *SpawnArrow(VECTOR *position, VECTOR *direction);
void *FireActorGun(Actor *actor, Actor *target, VECTOR *direction);
void *LaunchActorGrapple(Actor *actor, VECTOR *direction);
int GetGrappleStatus(void);
int ReleaseGrapple(void);
VECTOR *GetGrapplePosition(void);
int UseActorHealingPotion(Actor *actor);
int UseActorAntidote(Actor *actor);
int UseActorHealingRice(Actor *actor);
int RestoreActorBreath(Actor *actor);
void *PlaceActorMine(Actor *actor);
void *PlaceActorColoredRice(Actor *actor);
void *FireActorPoisonDart(Actor *actor, VECTOR *direction);
void *FireActorFireArrow(Actor *actor, VECTOR *direction);
void *UseActorInvisibility(Actor *actor);
void *UseActorConfusionPowder(Actor *actor);
void *UseActorTeleport(Actor *actor);
void UseActorFireBreath(Actor *actor);
ItemObject *SpawnSpitProjectile(VECTOR *position, VECTOR *direction);
void *SpawnActorCaltrops(Actor *actor);
void *ThrowActorGrenade(Actor *actor, VECTOR *direction);
void *ThrowActorSmokeBomb(Actor *actor);
void *ThrowActorPoisonedRice(Actor *actor);
void *ThrowActorSleepingBomb(Actor *actor, VECTOR *direction);

#endif
