#include "actor_ai.h"

/* Indexed by the weapon kind's high nibble. Both heavy slots and the final
 * blade slot deliberately share their controller; dispatch is unchecked. */
ActorThinkingFunction ActorCombatPrograms[ACTOR_COMBAT_PROGRAM_COUNT] = {
    ThinkActorUnarmed,
    ThinkActorBlade,
    ThinkActorHeavy,
    ThinkActorHeavy,
    ThinkActorRanged,
    ThinkActorBlade
};

/* Index zero, hard, normal, easy; compared with rand() & 255. */
int ActorCombatProbabilities[4] = {256, 192, 96, 64};
