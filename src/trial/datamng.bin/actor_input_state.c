#include "actor_ai.h"

/* Shared initial values. Mission setup selects the campaign save difficulty
 * or trial difficulty two; input dispatch publishes perception and radar. */
Actor *PlayerSpotter = 0;
int ActorRadarValue = 0;
int ActorPreviousRadarValue = 0;
short ActorAlertTimer = 0;
short GameDifficulty = 1;
int ActorFacingAngle = 0;
unsigned int ActorThinkingFlags = 0;
int ActorNearestDistance = 0;
short ActorVisibility = ACTOR_SIGHT_UNCHANGED;
short ActorPlayerInput = 0;
