#include "actor_ai.h"

int rand(void);

short ThinkActorWatch(void)
{
    short input;
    unsigned char item;

    if (ConcealmentMode >= CONCEALMENT_INVISIBLE)
        input = ThinkActorLookAround();
    else if (ActorNoticePosition.pad)
        input = GetActorMovementInput(ActorNoticePosition.vx - CurrentActorPosition->vx,
                                      ActorNoticePosition.vz - CurrentActorPosition->vz) & PAD_HORIZONTAL;
    else
        input = GetActorMovementInput(0, 0) & PAD_HORIZONTAL;

    if (!CurrentActorThinking->phase && CurrentActorThinking->target_distance < 16000 &&
        ActorFacingAngle < 300 &&
        (CurrentActor->motion.loop == 1 || (CurrentActor->motion.loop & 8)) &&
        GameDifficulty == GAME_DIFFICULTY_HARD)
    {
        item = (rand() & 1) ? ITEM_SHURIKEN : ITEM_POISON_DART;
        if (CurrentActor->inventory[item] && !(rand() % (GameDifficulty + 1)))
        {
            input = GetActorItemInput(item);
            if (input == PAD_USE_ITEM)
                CurrentActorThinking->phase = 1;
        }
    }
    return input;
}
