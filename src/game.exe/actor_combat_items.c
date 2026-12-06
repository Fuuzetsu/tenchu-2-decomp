#include "actor_ai.h"

int rand(void);

short ChooseActorCombatItem(short choices)
{
    short input = 0;

    if (GameDifficulty == ACTOR_ITEM_CHOOSER_DISABLED_DIFFICULTY)
        return 0;
    if (choices & ACTOR_COMBAT_ITEM_BOMBS)
    {
        if (!(rand() % ActorItemOdds[GameDifficulty - 1]) && CurrentActor->inventory[ITEM_GRENADE] &&
            !(CurrentActor->target->flags & ACTOR_ATTACK_CONTACT))
            input = GetActorItemInput(ITEM_GRENADE);
        else if (!(rand() % ActorItemOdds[GameDifficulty - 1]) && CurrentActor->inventory[ITEM_SMOKE_BOMB] &&
                 !(CurrentActor->target->flags & (ACTOR_ATTACK_CONTACT | ACTOR_BURNING)))
            input = GetActorItemInput(ITEM_SMOKE_BOMB);
        if (input)
            return input;
    }
    if (choices & ACTOR_COMBAT_ITEM_PROJECTILES)
    {
        if (!(rand() % ActorItemOdds[GameDifficulty - 1]) && CurrentActor->inventory[ITEM_SHURIKEN] &&
            !(CurrentActor->target->flags & ACTOR_ATTACK_CONTACT))
            input = GetActorItemInput(ITEM_SHURIKEN);
        else if (!(rand() % ActorItemOdds[GameDifficulty - 1]) && CurrentActor->inventory[ITEM_POISON_DART] &&
                 !(CurrentActor->target->flags & (ACTOR_ATTACK_CONTACT | ACTOR_POISONED)))
            input = GetActorItemInput(ITEM_POISON_DART);
        if (input)
            return input;
    }
    if (!(rand() % ActorItemOdds[GameDifficulty - 1]) && CurrentActor->inventory[ITEM_HEALING_RICE] &&
        CurrentActor->health < CurrentActor->max_health / 2)
        input = GetActorItemInput(ITEM_HEALING_RICE);
    return input;
}
