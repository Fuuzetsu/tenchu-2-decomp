#ifndef TENCHU2_TEXTURE_EFFECT_H
#define TENCHU2_TEXTURE_EFFECT_H

#include "effect.h"

typedef struct TextureAnimationEffect {
    short source_x[8], source_y[8];
    short width, height, target_x, target_y;
    unsigned char interval[8];
    unsigned char count, unknown31, timer, frame;
} TextureAnimationEffect;

typedef struct TextureScrollEffect {
    RECT rectangle;
    short target_x, target_y, buffer_x, buffer_y;
    short step_x, step_y;
    unsigned char unknown14, unknown15, interval, timer;
} TextureScrollEffect;

void DrawEmptyEffect(Effect *effect);
TextureAnimationEffect *CreateTextureAnimationEffect(void);
TextureScrollEffect *CreateTextureScrollEffect(void);
void RemoveTextureEffects(void);
void DrawTextureAnimationEffect(Effect *effect);
void InitTextureScrollEffect(Effect *effect);
void DrawTextureScrollEffect(Effect *effect);

#endif
