#include "effect.h"

/* Five explosion frames followed by the puff. SmokePuffSprite aliases element five;
 * it must not acquire a second overlapping definition. */
GsSPRITE ExplosionSprites[EFFECT_EXPLOSION_SPRITE_COUNT];
