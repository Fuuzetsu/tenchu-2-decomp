#include "actor_ai.h"

/* Only 22 register-allocation instructions differ; see PLAN.md. */

int rand(void);

short ThinkActorCorpse(void)
{
    int x, z;
    short input;

    input = 0;
    x = CurrentActorThinking->chase_offset.vx - CurrentActorPosition->vx;
    z = CurrentActorThinking->chase_offset.vz - CurrentActorPosition->vz;

    if (!CurrentActorThinking->phase)
    {
        if (!(CurrentActor->flags & ACTOR_WEAPON_DRAWN))
            ChangeCurrentActorAction(ACTOR_ACTION_DRAW_WEAPON, 1);
        input = GetActorMovementInput(x, z);
        if (((ActorThinkingFlags & (ACTOR_SOLID_CONTACT | ACTOR_TERRAIN_BLOCKED)) &&
             (input & PAD_HORIZONTAL)) || ActorFacingAngle < 300)
            input |= PAD_UP;
        if (SquareRoot0(x * x + z * z) < 2000)
        {
            if ((unsigned)(CurrentActor->kind - 0x6a) >= 5 &&
                (CurrentActor->kind & 0xf0) != 0x10)
                SetActorAlert(ACTOR_ALERT_FULL_DURATION);
            PlayActorVoice(CurrentActor, 9);
            CurrentActorThinking->phase = 1;
            CurrentActor->home = *CurrentActorPosition;
            CurrentActorThinking->functions[0] = (rand() & 1) ? ThinkActorWander : ThinkActorLookAround;
        }
        else if (CurrentActorThinking->idle_wait >= 300)
        {
            CurrentActor->home = *CurrentActorPosition;
            CurrentActorThinking->functions[0] = (rand() & 1) ? ThinkActorWander : ThinkActorLookAround;
        }
        else
            CurrentActorThinking->idle_wait++;
    }
    else if (CurrentActorThinking->phase == 1)
    {
        if (CurrentActorThinking->input_ticks)
        {
            input = CurrentActor->pad.buttons;
            CurrentActorThinking->input_ticks--;
        }
        else if (CurrentActor->motion.loop == 1 && !CurrentActor->pad.buttons)
        {
            input = PAD_LEFT;
            if (rand() & 1)
                input = PAD_RIGHT;
            CurrentActorThinking->input_ticks = 1024 / CurrentActor->turn + 1;
        }
    }
    return input;
}
