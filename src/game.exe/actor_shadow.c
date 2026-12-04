#include "actor.h"
#include "effect.h"
#include "model_draw.h"

int abs(int value);

enum {
    SHADOW_MAX_ALONG_HEIGHT = 1024,
    SHADOW_SCREEN_X_LIMIT = 192,
    SHADOW_SCREEN_Y_LIMIT = 152
};

void DrawActorShadow(Actor *actor)
{
    DrawFootShadow(actor->foot_points, actor->width);
}

void DrawFootShadow(VECTOR *feet, short width)
{
    VECTOR position;
    SVECTOR along, across, normal, scaled, opposite_along, opposite_across;
    long screen[4];
    POLY_GT4 quad;
    int floor_y[2];
    long perspective, flags;
    int squared_length, depth;

    floor_y[0] = feet[0].vy < feet[0].pad ? feet[0].pad : feet[0].vy;
    floor_y[1] = feet[1].vy < feet[1].pad ? feet[1].pad : feet[1].vy;
    position.vx = (feet[1].vx + feet[0].vx) >> 1;
    position.vy = (floor_y[1] + floor_y[0]) >> 1;
    position.vz = (feet[1].vz + feet[0].vz) >> 1;
    along.vx = ((feet[1].vx - feet[0].vx) * 3) >> 2;
    along.vy = ((floor_y[1] - floor_y[0]) * 3) >> 2;
    along.vz = ((feet[1].vz - feet[0].vz) * 3) >> 2;
    if (abs(along.vy) <= SHADOW_MAX_ALONG_HEIGHT) {
        squared_length = VectorNormalSS(&along, &normal);
        scaled.vx = (normal.vx * width) >> 12;
        scaled.vy = (normal.vy * width) >> 12;
        scaled.vz = (normal.vz * width) >> 12;
        if (squared_length < width * width) {
            along.vx = scaled.vx;
            along.vy = scaled.vy;
            along.vz = scaled.vz;
        }
        across.vx = -scaled.vz >> 1;
        across.vy = 0;
        across.vz = scaled.vx >> 1;
        SetEffectTransform(&position, 0);
        setVector(&opposite_along, -along.vx, -along.vy, -along.vz);
        setVector(&opposite_across, -across.vx, 0, -across.vz);
        depth = RotTransPers(&along, &screen[3], &perspective, &flags) >> 2;
        *(long *)&quad.x3 = screen[3];
        /* Only this first corner is clipped here. The original depth test
         * rejects zero but does not reject negative depths. */
        if (depth != 0 && depth <= ModelDepthLimit &&
            abs(quad.x3) <= SHADOW_SCREEN_X_LIMIT && abs(quad.y3) <= SHADOW_SCREEN_Y_LIMIT) {
            depth += RotTransPers3(&opposite_across, &across, &opposite_along,
                                   &screen[1], &screen[2], &screen[0],
                                   &perspective, &flags) >> 2;
            quad = ActorShadowQuad;
            *(long *)&quad.x0 = screen[0];
            *(long *)&quad.x1 = screen[1];
            *(long *)&quad.x2 = screen[2];
            *(long *)&quad.x3 = screen[3];
            DrawTexturedQuad(&quad, depth >> 1, 1);
        }
    }
}
