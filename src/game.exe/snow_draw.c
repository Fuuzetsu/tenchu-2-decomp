#include "weather.h"
#include "model_draw.h"

void *memcpy(void *target, const void *source, unsigned int bytes);
void *memset(void *target, int value, unsigned int bytes);
int rand(void);

void DrawSnow(void)
{
    ModelPart part;
    VECTOR position;
    GsSPRITE sprite;
    WeatherBlock *block = WeatherBlocks;
    int i, j, alive, depth;

    memcpy(&sprite, &SnowSprite, sizeof(sprite));
    memset(&part, 0, sizeof(part));
    /* Density limits a prefix of blocks rather than skipping block storage. */
    for (i = 0; i < WeatherBlockCount; block++, i += WeatherCountStep)
    {
        alive = 0;
        for (j = 0; j < WEATHER_PARTICLES_PER_BLOCK; j++)
        {
            if (block->time[j]-- > 0)
            {
                alive++;
                GetMoveVector(&position, 1, 0, rand() & 4095);
                block->velocity.vx = position.vx >> 7;
                block->velocity.vz = position.vz >> 7;
                position.vx = block->position[j].vx - block->velocity.vx;
                position.vy = block->position[j].vy - block->velocity.vy * block->time[j];
                position.vz = block->position[j].vz - block->velocity.vz;
                part.coord.coord.t[0] = position.vx;
                part.coord.coord.t[1] = position.vy;
                part.coord.coord.t[2] = position.vz;
                UpdateModelPart(&part);
                depth = ProjectModelPoint(&part.coord, (long *)&sprite.x);
                if (depth > 0)
                {
                    sprite.scaley = sprite.scalex = 128 * 9600 / (depth * 4);
                    DrawSprite(&sprite, depth);
                }
            }
        }
        if (!alive)
            ResetSnowBlock(block, 0);
    }
}
