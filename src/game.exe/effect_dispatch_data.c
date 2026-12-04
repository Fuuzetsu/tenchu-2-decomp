#include "effect.h"
#include "model_fragment.h"
#include "texture_effect.h"

void (*EffectDrawFunctions[EFFECT_HANDLER_COUNT])(Effect *) = {
    DrawWeaponTrail,
    DrawPointEffect,
    DrawRectangleEffect,
    DrawLineTrail,
    DrawTextureAnimationEffect,
    InitTextureScrollEffect,
    DrawTextureScrollEffect,
    DrawSpriteEffect,
    DrawProjectedQuadEffect,
    DrawBloodEffect,
    DrawBloodPool,
    DrawFragmentEffect,
    DrawQuadEffect,
    DrawWaterRipple,
    DrawEmptyEffect
};
