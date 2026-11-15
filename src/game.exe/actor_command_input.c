#include "actor_ai.h"

short GetActorCommandInput(short command)
{
    if (command == 0x910)
        PadCommands = ActorJumpingCommands;
    else
        PadCommands = ActorStandingCommands;
    return SetCommand(&CurrentActor->pad, command);
}
