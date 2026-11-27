#include "actor_ai.h"

short GetActorCommandInput(short command)
{
    if (command == ACTOR_ACTION_ATTACK_FORWARD)
        PadCommands = ActorJumpingCommands;
    else
        PadCommands = ActorStandingCommands;
    return SetCommand(&CurrentActor->pad, command);
}
