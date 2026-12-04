#include "actor.h"

short ActiveActorLimit = ACTOR_ACTIVE_DEFAULT;
short ActorCount = 0;
short ActorTextureSlot = ACTOR_TEXTURE_SLOT_COUNT - 1;
Actor *TrackedActor = 0;
