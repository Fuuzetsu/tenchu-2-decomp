#include "actor_ai.h"

void StartCurrentActorJump(void)
{
    short previous = CurrentAction;
    short forward = 0, side = 0;

    CommitActorRootPosition();
    PadCommands = ActorJumpingCommands;
    if (GetCommand(&CurrentActor->pad) == 0x607)
    {
        CurrentAction = 0x607;
        forward = 120;
    }
    else if (previous == 0x111)
    {
        CurrentAction = 0x606;
        forward = 150;
    }
    else if (CurrentInput & PAD_UP)
    {
        CurrentAction = 0x601;
        forward = 100;
    }
    else if (CurrentInput & PAD_DOWN)
    {
        CurrentAction = 0x602;
        forward = -100;
    }
    else if (CurrentInput & PAD_RIGHT)
    {
        CurrentAction = 0x603;
        side = -100;
    }
    else if (CurrentInput & PAD_LEFT)
    {
        CurrentAction = 0x604;
        side = 100;
    }
    else
        CurrentAction = 0x600;
    if (ChangeCurrentActorAction(CurrentAction, 0) < 0)
    {
        if ((unsigned short)CurrentAction - 0x606U < 2 ||
            ChangeCurrentActorAction(0x600, 0) < 0)
            CurrentAction = previous;
        if (CurrentAction == previous)
            return;
    }
    if (CurrentAction == 0x600)
        UpdateActorVelocity(-1);
    else
        GetMoveSpeed(CurrentActorVelocity, forward, side, CurrentActorRotation->vy);
    if (CurrentAction == 0x606)
    {
        PlayActorVoice(CurrentActor, 0x15);
        if (CurrentActor == PlayerActor)
            PlayActorVoice(CurrentActor, 0xc);
    }
    if (CurrentActor->terrain.height <= (short)CurrentActor->height &&
        (CurrentActor->flags & ACTOR_IN_WATER))
        SpawnCurrentActorSplash(0);
}
