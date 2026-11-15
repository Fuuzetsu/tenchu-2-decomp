#ifndef TENCHU2_SCREEN_EFFECT_H
#define TENCHU2_SCREEN_EFFECT_H

#include "graphics.h"

typedef struct ScreenBlendCell {
    short delay;
    short corner[4];
} ScreenBlendCell;

extern ScreenBlendCell ScreenBlendCells[64];
extern int ScreenBlendPattern;
extern int ScreenBlendTick, GameTick;
extern SPRT ScreenBlendPage0Left, ScreenBlendPage0Right;
extern SPRT ScreenBlendPage1UpperLeft, ScreenBlendPage1LowerLeft;
extern SPRT ScreenBlendPage1UpperRight, ScreenBlendPage1LowerRight;

void InitScreenBlendPattern(ScreenBlendCell *cell, short pattern);
void DrawColorScreenBlend(unsigned long color, int unused, short blend, int depth);
void PrepareScreenBlend(int depth);

#endif
