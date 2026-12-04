#include "actor.h"

/* Trial counts down its slots and uses row zero as the archive's native origin.
 * The row order is the reverse of GAME's, not a shared placement table. */
ActorTexturePlacement ActorTexturePlacements[ACTOR_TEXTURE_SLOT_COUNT] = {
    {448, 256, 384, 384},
    {448, 384, 384, 424},
    {512, 256, 400, 384},
    {512, 384, 400, 424},
    {576, 256, 416, 384},
    {576, 384, 416, 424}
};
