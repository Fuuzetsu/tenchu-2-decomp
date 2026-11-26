#include "actor_ai.h"

int rand(void);

short ChooseActorCombatItem(short choices)
{
    short input = 0;

    if (GameDifficulty == 3)
        return 0;
    if (choices & 1)
    {
        if (!(rand() % ActorItemOdds[GameDifficulty - 1]) && CurrentActor->inventory[6] &&
            !(CurrentActor->target->flags & ACTOR_ATTACK_CONTACT))
            input = GetActorItemInput(6);
        else if (!(rand() % ActorItemOdds[GameDifficulty - 1]) && CurrentActor->inventory[10] &&
                 !(CurrentActor->target->flags & 0x80200))
            input = GetActorItemInput(10);
        if (input)
            return input;
    }
    if (choices & 2)
    {
        if (!(rand() % ActorItemOdds[GameDifficulty - 1]) && CurrentActor->inventory[4] &&
            !(CurrentActor->target->flags & ACTOR_ATTACK_CONTACT))
            input = GetActorItemInput(4);
        else if (!(rand() % ActorItemOdds[GameDifficulty - 1]) && CurrentActor->inventory[8] &&
                 !(CurrentActor->target->flags & 0x80100))
            input = GetActorItemInput(8);
        if (input)
            return input;
    }
    if (!(rand() % ActorItemOdds[GameDifficulty - 1]) && CurrentActor->inventory[15] &&
        CurrentActor->health < CurrentActor->max_health / 2)
        input = GetActorItemInput(15);
    return input;
}
