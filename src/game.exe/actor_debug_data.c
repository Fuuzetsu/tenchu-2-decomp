#include "actor_ai.h"

DebugMenuEntry ActorRouteErrorMenu[2] = {
    {-1, ActorRouteSlotFullText},
    {0, 0}
};

/* Display names indexed by the four thinking-code nibbles. Empty entries share
 * the route formatter's empty string; none of these arrays has a sentinel. */
char *ActorIdleMenuLabels[9] = {
    "NONE", "PLY1", "PLY2", "WATCH", "SEARCH", "TRACE", "SLEEP",
    ActorRouteEmptyText, "PATROL"
};
char *ActorNoticeMenuLabels[5] = {
    ActorRouteEmptyText, "CONFIRM", "CONTACT", ActorRouteEmptyText,
    ActorRouteEmptyText
};
char *ActorCombatMenuLabels[8] = {
    ActorRouteEmptyText, "ATTACK", "POINT", "AREA", "HITAWAY", "ESCAPE",
    ActorRouteEmptyText, ActorRouteEmptyText
};
char *ActorLostTargetMenuLabels[3] = {
    ActorRouteEmptyText, "ABANDON", "CHASE"
};
