#include "trial_ai.h"

short ThinkActorPatrol(void)
{
    short input = 0;
    int x, z, distance;

    x = PlayerActor->position->vx - CurrentActor->position->vx;
    z = PlayerActor->position->vz - CurrentActor->position->vz;
    distance = SquareRoot0(x * x + z * z);
    if (CurrentActor->kind == ACTOR_KIND_KIKU ||
        (CurrentActor->kind == ACTOR_KIND_MATSUNOSHIN &&
         (TrialMissionFlags & TRIAL_MISSION_OBJECTIVE_MASK) == TRIAL_OBJECTIVE_PROTECT))
    {
        if (CurrentActor->kind == ACTOR_KIND_MATSUNOSHIN && TrialProtectionPhase == TRIAL_PROTECT_FACE_PLAYER)
        {
            CurrentActor->thinking.target_angle =
                GetDirection(x, z, CurrentActor->rotation->vy);
            if (CurrentActorThinking->target_angle > 300)
                input = PAD_RIGHT;
            else if (CurrentActorThinking->target_angle < -300)
                input = PAD_LEFT;
            return input;
        }
        if (ActorAlertTimer)
        {
            if (CurrentActor->kind == ACTOR_KIND_KIKU)
                return input;
            if (!(GameTick % 30))
            {
                if (CurrentActor->pad.buttons & PAD_HORIZONTAL)
                    input = 0;
                else
                {
                    input = PAD_RIGHT;
                    if (rand() & 1)
                        input = PAD_LEFT;
                }
            }
            else if (CurrentActor->pad.buttons & PAD_HORIZONTAL)
                input = CurrentActor->pad.buttons;
            return input;
        }
        if (__builtin_abs(x) > 8000 || __builtin_abs(z) > 8000)
        {
            if (CurrentActor->kind == ACTOR_KIND_KIKU)
            {
                if (!(GameTick % 120))
                    PlayActorVoice(CurrentActor, ACTOR_VOICE_ALERT);
            }
            else
                input = GetActorMovementInput(
                    PlayerActor->position->vx - CurrentActorPosition->vx,
                    PlayerActor->position->vz - CurrentActorPosition->vz) & PAD_HORIZONTAL;
            return input;
        }
        if (CurrentActor->kind == ACTOR_KIND_KIKU && distance > 750)
        {
            input = GetActorMovementInput(x, z);
            if ((input & PAD_UP) &&
                __builtin_abs(CurrentActorThinking->floor_heights[ACTOR_AHEAD]) > 5000 &&
                CurrentActorThinking->floor_heights[ACTOR_AHEAD] != TERRAIN_MISSING)
                input &= ~PAD_UP;
            return input;
        }
    }
    if (!CurrentActorThinking->forced_input)
    {
        if ((CurrentActor->flags & ACTOR_WEAPON_DRAWN) && CurrentActor->health > 0)
            ChangeCurrentActorAction(ACTOR_ACTION_SHEATHE_WEAPON, 1);
        input = GetActorPatrolInput(CurrentActor);
    }
    return input;
}
