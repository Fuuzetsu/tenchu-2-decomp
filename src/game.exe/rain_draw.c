#include "weather.h"
#include "model_draw.h"

void *memcpy(void *target, const void *source, unsigned int bytes);
void *memset(void *target, int value, unsigned int bytes);
int abs(int value);

void DrawRain(void)
{
    ModelPart part;
    VECTOR position;
    SVECTOR start, end;
    GsSPRITE sprite;
    LINE_G2 line;
    long unused;
    WeatherBlock *block = WeatherBlocks;
    int i, j, alive, depth;

    memcpy(&sprite, &RainSplashSprite, sizeof(sprite));
    line.r0 = block->color[0];
    line.g0 = block->color[1];
    line.b0 = block->color[2];
    line.r1 = 0;
    line.g1 = 0;
    line.b1 = 0;
    memset(&part, 0, sizeof(part));
    memset(&start, 0, sizeof(start));
    end.vx = -(unsigned short)block->velocity.vx * 2;
    end.vy = -(unsigned short)block->velocity.vy * 2;
    end.vz = -(unsigned short)block->velocity.vz * 2;
    /* Density limits a prefix of blocks rather than skipping block storage. */
    for (i = 0; i < WeatherBlockCount; block++, i += WeatherCountStep)
    {
        alive = 0;
        for (j = 0; j < WEATHER_PARTICLES_PER_BLOCK; j++)
        {
            if (block->time[j]-- > 0)
            {
                alive++;
                position.vx = block->position[j].vx;
                position.vy = block->position[j].vy - block->velocity.vy * block->time[j];
                position.vz = block->position[j].vz;
                SetEffectTransform(&position, 0);
                depth = RotTransPers3(&start, &end, &start, (long *)&line.x0,
                    (long *)&line.x1, &unused, 0, 0) >> 2;
                if (depth != 0 && depth <= ModelDepthLimit &&
                    abs(line.x1) <= 192 && abs(line.y1) <= 152)
                    DrawGouraudLine(&line, DRAW_BLEND_ENABLE | 1, depth);
            }
            else if (block->time[j] < -2)
            {
                if (block->time[j] < -3)
                    continue;
                alive++;
                part.coord.coord.t[0] = block->position[j].vx;
                part.coord.coord.t[1] = block->position[j].vy;
                part.coord.coord.t[2] = block->position[j].vz;
                UpdateModelPart(&part);
                depth = ProjectModelPoint(&part.coord, (long *)&sprite.x);
                if (depth > 0)
                {
                    sprite.scaley = sprite.scalex = 512 * 9600 / (depth * 4);
                    DrawSprite(&sprite, depth);
                }
            }
        }
        if (!alive)
            ResetRainBlock(block, 0);
    }
}
