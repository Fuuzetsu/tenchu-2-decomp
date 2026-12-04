#include "weather.h"
#include "memory.h"
#ifdef CAMPAIGN_RAIN_THUNDER
#include "sequence.h"
#endif

/* Rain has a fixed allocation; its argument controls the thunder callback. */
int InitRain(int mode)
{
    WeatherBlock *block;
    int i, j;

    WeatherThunderMode = mode;
    /* After publishing the thunder setting, use the base particle density. */
    mode = 0;
    block = WeatherBlocks = valloc(sizeof(WeatherBlock) * WEATHER_BASE_BLOCK_COUNT);
    if (!block)
        return 0;
    WeatherDraw = DrawRain;
    WeatherAfterUpdate = 0;
#ifdef CAMPAIGN_RAIN_THUNDER
    if ((SequenceRecords[CurrentSequence].kind & 0xf0) != 0x10 && WeatherThunderMode > 0)
        WeatherAfterUpdate = UpdateThunder;
#endif
    for (i = 0; i < (WEATHER_BASE_BLOCK_COUNT << mode); block++, i++)
    {
        block->velocity.vx = 0;
        block->velocity.vy = 0;
        block->velocity.vz = 0;
        for (j = 0; j < WEATHER_PARTICLES_PER_BLOCK; j++)
        {
            block->time[j] = (j + i) * 2 - 32;
            if (block->time[j] <= 0)
                block->time[j] = -4;
            block->position[j].vx = 0;
            block->position[j].vy = 0;
            block->position[j].vz = 0;
        }
    }
    WeatherCountStep = 1;
    WeatherEnabled = 1;
    WeatherBlockCount = WEATHER_BASE_BLOCK_COUNT << mode;
    return 0;
}

void SetRainDensity(int density)
{
    if (WeatherBlockCount >= (WEATHER_BASE_BLOCK_COUNT << density))
        WeatherCountStep = WeatherBlockCount / (WEATHER_BASE_BLOCK_COUNT << density);
}
