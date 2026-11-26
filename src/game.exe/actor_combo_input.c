#include "actor_ai.h"

int rand(void);

short GetActorComboInput(int reach, short cone)
{
    short input = 0;

    if (CurrentActor->motion.count != AttackDefinitions[CurrentActor->attack_index].combo_frame)
        return 0;
    if ((CurrentActorThinking->target_distance < reach && ActorFacingAngle < cone) ||
        !(rand() % (GameDifficulty + 1)))
    {
        if (CurrentActorThinking->target_angle > 300)
            input = PAD_RIGHT;
        else if (CurrentActorThinking->target_angle < -300)
            input = PAD_LEFT;
        input |= 0x8000;
    }
    if (CurrentActor->pad.buttons & 0x8000)
        input &= 0x7fff;
    return input;
}
