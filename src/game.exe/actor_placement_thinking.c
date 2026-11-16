#include "actor_ai.h"

void SetActorPlacementThinking(int index, unsigned short thinking)
{
    ActorPlacement *placement = &ActorPlacements[index];

    placement->thinking = thinking;
}
