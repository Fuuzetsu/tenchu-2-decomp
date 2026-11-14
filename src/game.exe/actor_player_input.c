#include "actor_ai.h"

short IgnoreActorInput(void)
{
    return 0;
}

short ReadCurrentActorPad1(void)
{
    return GetPadInput(&CurrentActor->pad, 0);
}

short ReadCurrentActorPad2(void)
{
    return GetPadInput(&CurrentActor->pad, 1);
}
