#include "effect.h"

void DrawScreenOverlay(short scale, unsigned int color)
{
    GsSPRITE *sprite = &ScreenOverlaySprite;
    *(unsigned int *)&sprite->r = color;
    sprite->scalex = sprite->scaley = scale;
    DrawSprite(sprite, 1);
}
