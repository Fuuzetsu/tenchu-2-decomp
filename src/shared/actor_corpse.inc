#include "actor_ai.h"

int rand(void);

short ThinkActorCorpse(void)
{
    enum { CORPSE_APPROACH, CORPSE_LOOK_AROUND };
    enum { CORPSE_APPROACH_RANGE = 2000, CORPSE_APPROACH_TIMEOUT = 300 };
    int x, z;
    short input;

    input = 0;
    x = CurrentActorThinking->chase_offset.vx - CurrentActorPosition->vx;
    z = CurrentActorThinking->chase_offset.vz - CurrentActorPosition->vz;

    if (CurrentActorThinking->phase == CORPSE_APPROACH)
    {
        if (!(CurrentActor->flags & ACTOR_WEAPON_DRAWN))
            ChangeCurrentActorAction(ACTOR_ACTION_DRAW_WEAPON, 1);
        input = GetActorMovementInput(x, z);
        if ((ActorThinkingFlags & (ACTOR_SOLID_CONTACT | ACTOR_TERRAIN_BLOCKED)) &&
            (input & PAD_HORIZONTAL))
            input |= PAD_UP;
        else if (ActorFacingAngle < 300)
            input |= PAD_UP;
        if (SquareRoot0(x * x + z * z) < CORPSE_APPROACH_RANGE)
        {
            if (
#if !TRIAL_ACTOR_CONTROLS
                (unsigned)(CurrentActor->kind - 0x6a) >= 5 &&
#endif
                (CurrentActor->kind & ACTOR_KIND_GROUP_MASK) != 0x10)
                SetActorAlert(ACTOR_ALERT_FULL_DURATION);
            PlayActorVoice(CurrentActor, ACTOR_VOICE_SEARCH);
            CurrentActorThinking->phase = CORPSE_LOOK_AROUND;
            CurrentActor->home = *CurrentActorPosition;
#if TRIAL_ACTOR_CONTROLS
            CurrentActorThinking->functions[ACTOR_AWARENESS_IDLE] = ThinkActorLookAround;
#else
            CurrentActorThinking->functions[ACTOR_AWARENESS_IDLE] =
                (rand() & 1) ? ThinkActorWander : ThinkActorLookAround;
#endif
        }
        /* Timeout changes home/idle behavior without advancing this phase. */
        else if (CurrentActorThinking->idle_wait >= CORPSE_APPROACH_TIMEOUT)
        {
            CurrentActor->home = *CurrentActorPosition;
#if TRIAL_ACTOR_CONTROLS
            CurrentActorThinking->functions[ACTOR_AWARENESS_IDLE] = ThinkActorLookAround;
#else
            CurrentActorThinking->functions[ACTOR_AWARENESS_IDLE] =
                (rand() & 1) ? ThinkActorWander : ThinkActorLookAround;
#endif
        }
        else
            CurrentActorThinking->idle_wait++;
    }
    else if (CurrentActorThinking->phase == CORPSE_LOOK_AROUND)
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
