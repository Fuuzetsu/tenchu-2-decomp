#include "actor_ai.h"

int rand(void);

short ThinkActorWatch(void)
{
    short input;
    unsigned char item;

    if (ConcealmentMode >= 2)
        input = ThinkActorLookAround();
    else if (ActorNoticePosition.pad)
        input = GetActorMovementInput(ActorNoticePosition.vx - CurrentActorPosition->vx,
                                      ActorNoticePosition.vz - CurrentActorPosition->vz) & 0xa0;
    else
        input = GetActorMovementInput(0, 0) & 0xa0;

    if (!CurrentActorThinking->phase && CurrentActorThinking->target_distance < 16000 &&
        ActorFacingAngle < 300 &&
        (CurrentActor->motion.loop == 1 || (CurrentActor->motion.loop & 8)) &&
        GameDifficulty == 1)
    {
        item = (rand() & 1) ? 4 : 8;
        if (CurrentActor->inventory[item] && !(rand() % (GameDifficulty + 1)))
        {
            input = GetActorItemInput(item);
            if (input == 0x1000)
                CurrentActorThinking->phase = 1;
        }
    }
    return input;
}
