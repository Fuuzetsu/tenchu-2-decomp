#include "actor_ai.h"

/* Hard, normal, easy; indexed by GameDifficulty - 1 without bounds checks. */
short ActorAlertDurations[3] = {600, 450, 300};
