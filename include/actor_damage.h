#ifndef TENCHU2_ACTOR_DAMAGE_H
#define TENCHU2_ACTOR_DAMAGE_H

#include "actor_control.h"

extern Actor *DamageFocusActor;
extern short GameDifficulty;
extern int StoryDamage;
extern char DamageDeathMusicPath[];

short IsActorStealthVulnerable(Actor *actor);
int IgnoreActorInput(void);
void DropHeldActorItem(Actor *actor, short mode, short item);
void HideHeldActorItem(void);
void SpawnHitSparks(VECTOR *position, int impact);
void SpawnActorBurn(Actor *actor, int parameters);
void AlertActorDamage(void);
void SpawnActorHealing(Actor *actor, short mode);
void ResurrectActor(Actor *actor, Actor *attacker);
void ShowActorHealth(Actor *actor);
void SpawnHitBlood(VECTOR *position, short angle);

#endif
