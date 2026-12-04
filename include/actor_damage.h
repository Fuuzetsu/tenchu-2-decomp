#ifndef TENCHU2_ACTOR_DAMAGE_H
#define TENCHU2_ACTOR_DAMAGE_H

#include "actor_control.h"
#include "hud.h"

/* Water and terrain contacts interrupt either side of a stealth pair. Falling
 * attacks allow the attacker to be airborne; the victim still requires stable
 * contact. */
enum {
    ACTOR_STEALTH_TERRAIN_MASK = ACTOR_IN_WATER | ACTOR_BLOCKER_CONTACT |
        ACTOR_TERRAIN_BLOCKED | ACTOR_TERRAIN_STEPS,
    ACTOR_STEALTH_CONTACT_MASK = ACTOR_STEALTH_TERRAIN_MASK | ACTOR_AIRBORNE
};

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
void SpawnHitBlood(VECTOR *position, short angle);
void SpawnCorpseBloodPool(Actor *actor);

#endif
