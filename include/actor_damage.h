#ifndef TENCHU2_ACTOR_DAMAGE_H
#define TENCHU2_ACTOR_DAMAGE_H

#include "actor_control.h"

extern Actor *DamageFocusActor;
extern int StoryDamage;
extern char DamageDeathMusicPath[];

short IsActorStealthVulnerable(Actor *actor);
struct ItemObject *DropHeldActorItem(Actor *actor, VECTOR *position, int item);
void HideHeldActorItem(void);
void SpawnHitSparks(VECTOR *position, int impact);
void SpawnActorBurn(Actor *actor, int parameters);
void SpawnActorHealing(Actor *actor, int mode);
void SpawnActorFlameFan(Actor *actor);
void *ResurrectActor(Actor *actor, Actor *attacker);
void ShowActorHealth(Actor *actor);
void SpawnHitBlood(VECTOR *position, short angle);
void SpawnCorpseBloodPool(Actor *actor);

#endif
