#ifndef TENCHU2_SCREEN_EFFECT_H
#define TENCHU2_SCREEN_EFFECT_H

#include "graphics.h"

enum ScreenBlendPatternKind {
    SCREEN_BLEND_PATTERN_UNSET = -1,
    SCREEN_BLEND_UNIFORM,
    SCREEN_BLEND_SIDE_GRADIENT,
    SCREEN_BLEND_TOP_BOTTOM_GRADIENT,
    SCREEN_BLEND_DIAGONAL_GRADIENT,
    SCREEN_BLEND_CORNER_GRADIENT
};

enum {
    SCREEN_BLEND_GRID_WIDTH = 8,
    SCREEN_BLEND_GRID_HEIGHT = 8,
    SCREEN_BLEND_CELL_COUNT = SCREEN_BLEND_GRID_WIDTH * SCREEN_BLEND_GRID_HEIGHT
};

typedef struct ScreenBlendCell {
    short delay;
    short corner_delay[4];
} ScreenBlendCell;

extern ScreenBlendCell ScreenBlendCells[SCREEN_BLEND_CELL_COUNT];
extern int ScreenBlendPattern;
extern int ScreenBlendTick, GameTick;
extern SPRT ScreenBlendPage0Left, ScreenBlendPage0Right;
extern SPRT ScreenBlendPage1UpperLeft, ScreenBlendPage1LowerLeft;
extern SPRT ScreenBlendPage1UpperRight, ScreenBlendPage1LowerRight;

void InitScreenBlendPattern(ScreenBlendCell *cell, short pattern);
void DrawColorScreenBlend(unsigned long color, int unused, short blend, int depth);
void PrepareScreenBlend(int depth);

#endif
