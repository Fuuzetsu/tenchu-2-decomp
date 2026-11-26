#include "actor_ai.h"

short GetActorItemInput(unsigned char item)
{
    CurrentActor->selected = item;
    return PAD_USE_ITEM;
}
