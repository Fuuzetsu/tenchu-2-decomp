#include "weather.h"
#include "memory.h"
#include "sequence.h"

int InitRain(short thunder)
{
    WeatherBlock *block;
    int density = 0;
    int i, j;

    WeatherThunderMode = thunder;
    block = WeatherBlocks = valloc(sizeof(WeatherBlock) * 8);
    if (!block)
        return 0;
    WeatherDraw = DrawRain;
    WeatherAfterUpdate = 0;
    if ((SequenceRecords[CurrentSequence].kind & 0xf0) != 0x10 && WeatherThunderMode > 0)
        WeatherAfterUpdate = UpdateThunder;
    for (i = 0; i < (8 << density); block++, i++)
    {
        block->velocity.vx = 0;
        block->velocity.vy = 0;
        block->velocity.vz = 0;
        for (j = 0; j < 16; j++)
        {
            block->time[j] = (j + i) * 2 - 32;
            if (block->time[j] <= 0)
                block->time[j] = -4;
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

void SetRainDensity(int density)
{
    if (WeatherBlockCount >= (8 << density))
        WeatherStride = WeatherBlockCount / (8 << density);
}
