#include "actor_ai.h"

/* Initial module values; LoadMissionActors later selects difficulty two and
 * input dispatch publishes per-actor flags, perception and radar state. */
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
