#include "actor_ai.h"

void StartCurrentActorJump(void)
{
    short previous = CurrentAction;
    short forward = 0, side = 0;

    CommitActorRootPosition();
    PadCommands = ActorJumpingCommands;
    if (GetCommand(&CurrentActor->pad) == ACTOR_ACTION_JUMP_TURN)
    {
        CurrentAction = ACTOR_ACTION_JUMP_TURN;
        forward = 120;
    }
    else if (previous == ACTOR_ACTION_READY_DODGE_FORWARD)
    {
        CurrentAction = ACTOR_ACTION_JUMP_LONG;
        forward = 150;
    }
    else if (CurrentInput & PAD_UP)
    {
        CurrentAction = ACTOR_ACTION_JUMP_FORWARD;
        forward = 100;
    }
    else if (CurrentInput & PAD_DOWN)
    {
        CurrentAction = ACTOR_ACTION_JUMP_BACKWARD;
        forward = -100;
    }
    else if (CurrentInput & PAD_RIGHT)
    {
        CurrentAction = ACTOR_ACTION_JUMP_RIGHT;
        side = -100;
    }
    else if (CurrentInput & PAD_LEFT)
    {
        CurrentAction = ACTOR_ACTION_JUMP_LEFT;
        side = 100;
    }
    else
        CurrentAction = ACTOR_ACTION_JUMP_NEUTRAL;
    /* A successful neutral-clip fallback leaves CurrentAction unchanged. */
    if (ChangeCurrentActorAction(CurrentAction, 0) < 0)
    {
        if ((unsigned short)CurrentAction - (unsigned int)ACTOR_ACTION_JUMP_LONG < 2 ||
            ChangeCurrentActorAction(ACTOR_ACTION_JUMP_NEUTRAL, 0) < 0)
            CurrentAction = previous;
        if (CurrentAction == previous)
            return;
    }
    if (CurrentAction == ACTOR_ACTION_JUMP_NEUTRAL)
        UpdateActorVelocity(-1);
    else
        GetMoveSpeed(CurrentActorVelocity, forward, side, CurrentActorRotation->vy);
    if (CurrentAction == ACTOR_ACTION_JUMP_LONG)
    {
        PlayActorVoice(CurrentActor, ACTOR_SOUND_LONG_JUMP);
        if (CurrentActor == PlayerActor)
            PlayActorVoice(CurrentActor, 0xc);
    }
    if (CurrentActor->terrain.height <= (short)CurrentActor->height &&
        (CurrentActor->flags & ACTOR_IN_WATER))
        SpawnCurrentActorSplash(ACTOR_SPLASH_SMALL);
}
