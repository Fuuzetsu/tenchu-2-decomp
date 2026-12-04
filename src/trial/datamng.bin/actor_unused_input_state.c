#include "actor_ai.h"

/* The player input update resets these retained slots. The observed code never
 * assigns a candidate actor or compares the second slot, so their original
 * selection role remains unknown. */
Actor *ActorUnknownE848 = 0;
int ActorUnknownE84C = 0x7fffffff;
