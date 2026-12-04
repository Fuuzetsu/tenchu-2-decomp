#include "weather.h"
#include "camera.h"
#include "terrain.h"

int rand(void);

void ResetRainBlock(WeatherBlock *block, int delay)
{
    int i;

    block->velocity.vx = 0;
    block->velocity.vy = 480;
    block->velocity.vz = 0;
    block->color[0] = 16;
    block->color[1] = 24;
    block->color[2] = 24;
    for (i = 0; i < WEATHER_PARTICLES_PER_BLOCK; i++)
    {
        block->time[i] = (i + delay) * 2;
        block->position[i].vx = CameraReferenceView.vrx + (rand() & 0x3fff) - 8192;
        block->position[i].vy = -0x40000000;
        block->position[i].vz = CameraReferenceView.vrz + (rand() & 0x3fff) - 8192;
        TerrainCurrentNode = 0;
        block->position[i].vy = GetTerrainHeight(block->position[i].vx,
            block->position[i].vy, block->position[i].vz, TERRAIN_HEIGHT_SURFACE);
        if (block->position[i].vy == TERRAIN_MISSING)
            block->time[i] = -4;
    }
}
