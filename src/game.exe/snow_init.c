#include "weather.h"
#include "memory.h"

int InitSnow(int density)
{
    WeatherBlock *block;
    int i, j;

    block = valloc(sizeof(WeatherBlock) * (8 << density));
    WeatherBlocks = block;
    if (!block)
        return 0;
    WeatherDraw = DrawSnow;
    for (i = 0; i < (8 << density); block++, i++)
    {
        block->velocity.vx = 0;
        block->velocity.vy = 0;
        block->velocity.vz = 0;
        for (j = 0; j < 16; j++)
        {
            block->time[j] = (j + i) * 8 - 128;
            block->position[j].vx = 0;
            block->position[j].vy = 0;
            block->position[j].vz = 0;
        }
    }
    WeatherStride = 1;
    WeatherEnabled = 1;
    WeatherBlockCount = 8 << density;
    return 0;
}

void SetSnowDensity(int density)
{
    if (WeatherBlockCount >= (8 << density))
        WeatherStride = WeatherBlockCount / (8 << density);
}
