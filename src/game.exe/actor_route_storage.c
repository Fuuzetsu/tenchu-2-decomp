#include "actor_ai.h"

/* Index zero is the no-route slot. Clearing and file copies include it,
 * but FindFreeActorRoute starts at one. */
ActorRoute ActorRoutes[ACTOR_ROUTE_COUNT];
