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
        input |= PAD_ATTACK;
    }
    if (CurrentActor->pad.buttons & PAD_ATTACK)
        input &= (0xffff & ~PAD_ATTACK);
    return input;
}
