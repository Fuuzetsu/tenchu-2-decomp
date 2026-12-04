#include "actor.h"

/* The campaign's loot-table slot contains only its terminator in trial.
 * Its identity is inferred from the identical sentinel layout and its position
 * between ActorDefinitions and MapActorKinds; no trial reader is identified. */
ActorLootDefinition ActorLootDefinitions[1] = {
    {-1, {0, 0, 0, 0, 0, 0}}
};
