#include "weather.h"
#include "camera.h"
#include "terrain.h"

int rand(void);

void ResetSnowBlock(WeatherBlock *block, int delay)
{
    int i;

    block->velocity.vx = 0;
    block->velocity.vy = 120;
    block->velocity.vz = 0;
    for (i = 0; i < WEATHER_PARTICLES_PER_BLOCK; i++)
    {
        block->time[i] = (i + delay) * 8;
        block->position[i].vx = CameraReferenceView.vrx + (rand() & 0x3fff) - 8192;
        block->position[i].vy = -0x40000000;
        block->position[i].vz = CameraReferenceView.vrz + (rand() & 0x3fff) - 8192;
        block->position[i].vy = GetTerrainHeight(block->position[i].vx,
            block->position[i].vy, block->position[i].vz, TERRAIN_HEIGHT_SURFACE);
        if (block->position[i].vy == TERRAIN_MISSING)
            block->time[i] = -4;
    }
}
