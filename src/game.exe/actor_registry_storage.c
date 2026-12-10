#include "actor.h"

/* GAME and TRIAL each leave 144 bytes before ActorWallProbe. Represent that
 * complete interval as pointer storage; the original declaration's bound is
 * unknown. The 36-entry activation groups corroborate this inferred extent.
 * CreateActor still appends without checking a limit. */
Actor *Actors[36];
