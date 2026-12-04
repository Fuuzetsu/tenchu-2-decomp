#include "actor_ai.h"

/* Route actions use these five entries in order. Action three has no label. */
char ActorRouteStayText[] = "STAY";
char ActorRouteLeftText[] = "LEFT";
char ActorRouteRightText[] = "RIGHT";
char ActorRouteEmptyText[] = "";
char ActorRouteBackText[] = "BACK";

char ActorRouteHeaderFormat[] = "[%d] N_PATH : %d/8";
char ActorRoutePointFormat[] = "TP%d(%d,%d) %s %d";
char ActorPlacementSeparator[] = "------------------";
