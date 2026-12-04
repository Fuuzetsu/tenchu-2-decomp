#include "actor.h"

/* Campaign allocation counts toward slot five, the archive's native location.
 * Fields are image X/Y followed by palette X/Y in VRAM words. */
ActorTexturePlacement ActorTexturePlacements[ACTOR_TEXTURE_SLOT_COUNT] = {
    {576, 384, 416, 424},
    {576, 256, 416, 384},
    {512, 384, 400, 424},
    {512, 256, 400, 384},
    {448, 384, 384, 424},
    {448, 256, 384, 384}
};
