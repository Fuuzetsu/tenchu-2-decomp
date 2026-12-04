#include "weather.h"
#include "memory.h"

int InitSnow(int density)
{
    WeatherBlock *block;
    int i, j;

    block = valloc(sizeof(WeatherBlock) * (WEATHER_BASE_BLOCK_COUNT << density));
    WeatherBlocks = block;
    if (!block)
        return 0;
    WeatherDraw = DrawSnow;
    /* The existing post-weather callback is retained, including thunder. */
    for (i = 0; i < (WEATHER_BASE_BLOCK_COUNT << density); block++, i++)
    {
        block->velocity.vx = 0;
        block->velocity.vy = 0;
        block->velocity.vz = 0;
        for (j = 0; j < WEATHER_PARTICLES_PER_BLOCK; j++)
        {
            block->time[j] = (j + i) * 8 - 128;
            block->position[j].vx = 0;
            block->position[j].vy = 0;
            block->position[j].vz = 0;
        }
    }
    WeatherCountStep = 1;
    WeatherEnabled = 1;
    WeatherBlockCount = WEATHER_BASE_BLOCK_COUNT << density;
    return 0;
}

void SetSnowDensity(int density)
{
    if (WeatherBlockCount >= (WEATHER_BASE_BLOCK_COUNT << density))
        WeatherCountStep = WeatherBlockCount / (WEATHER_BASE_BLOCK_COUNT << density);
}
