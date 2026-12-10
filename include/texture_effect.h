#ifndef TENCHU2_TEXTURE_EFFECT_H
#define TENCHU2_TEXTURE_EFFECT_H

#include "effect.h"

enum { TEXTURE_ANIMATION_FRAME_CAPACITY = 8 };

enum TextureScrollStartup {
    TEXTURE_SCROLL_COPY = 0,
    TEXTURE_SCROLL_WAIT = 1,
    TEXTURE_SCROLL_START = 2
};

/* Copy X/width values are VRAM halfwords; Y/height values count rows.
 * A zero countdown emits a frame, then reloads its delay: delay + 1 calls per
 * frame. next_frame already advances while the displayed frame is held. */
typedef struct TextureAnimationEffect {
    short source_x[TEXTURE_ANIMATION_FRAME_CAPACITY];
    short source_y[TEXTURE_ANIMATION_FRAME_CAPACITY];
    short width, height, target_x, target_y;
    unsigned char delay[TEXTURE_ANIMATION_FRAME_CAPACITY];
    unsigned char frame_count;
    unsigned char unknown31; /* Pool-cleared; no recovered animation consumer. */
    unsigned char ticks_left, next_frame;
} TextureAnimationEffect;

typedef struct TextureScrollEffect {
    RECT rectangle; /* Current source window; buffer is its wrap origin. */
    short target_x, target_y, buffer_x, buffer_y;
    short step_x, step_y;
    /* Both are explicitly zeroed by map setup; scrolling never reads them. */
    unsigned char unknown14, unknown15;
    /* timer first counts startup phases, then counts down between moves. */
    unsigned char delay, timer;
} TextureScrollEffect;

void DrawEmptyEffect(Effect *effect);
TextureAnimationEffect *CreateTextureAnimationEffect(void);
TextureScrollEffect *CreateTextureScrollEffect(void);
void RemoveTextureEffects(void);
void DrawTextureAnimationEffect(Effect *effect);
void InitTextureScrollEffect(Effect *effect);
void DrawTextureScrollEffect(Effect *effect);

#endif
