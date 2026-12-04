#include "item.h"

int UseActorHealingPotion(Actor *actor)
{
    actor->health = actor->max_health;
    return 0;
}

int UseActorAntidote(Actor *actor)
{
    actor->flags &= ~ACTOR_POISONED;
    actor->health += 20;
    if (actor->health >= actor->max_health)
        actor->health = actor->max_health;
    return 0;
}

int UseActorHealingRice(Actor *actor)
{
    actor->health += 20;
    if (actor->health >= actor->max_health)
        actor->health = actor->max_health;
    return 0;
}

int RestoreActorBreath(Actor *actor)
{
    actor->breath = ACTOR_BREATH_MAX;
    return 0;
}
