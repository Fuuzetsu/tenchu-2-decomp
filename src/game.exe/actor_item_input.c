#include "actor_ai.h"

short GetActorItemInput(unsigned char item)
{
    CurrentActor->selected = item;
    return 0x1000;
}
