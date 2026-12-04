#include "actor_ai.h"

/* The player input update resets these retained slots; GAME also clears the
 * pointer on placement removal. No candidate assignment or comparison of the
 * second slot is known, so their original selection role remains unknown. */
Actor *ActorUnknownE848 = 0;
int ActorUnknownE84C = 0x7fffffff;
