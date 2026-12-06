#include "actor.h"
#include "texture_effect.h"
#include "weather.h"

static inline void ConfigureMapWaterLayer(TextureScrollEffect *scroll,
                                         short target_y, short buffer_x, short speed)
{
    scroll->rectangle.x = 0;
    scroll->rectangle.y = 0;
    scroll->rectangle.w = 16;
    scroll->rectangle.h = 64;
    scroll->target_x = 384;
    scroll->target_y = target_y;
    scroll->buffer_x = buffer_x;
    scroll->buffer_y = 256;
    scroll->step_x = 0;
    scroll->step_y = speed;
    scroll->unknown14 = 0;
    scroll->delay = 0;
    scroll->unknown15 = 0;
}

void InitMapEffects(short map)
{
    TextureScrollEffect *scroll;

    switch (map) {
    case GAME_MAP_TEMPLE_OF_DREAMS:
        if (CurrentResource != 16) {
            InitSnow(0);
            break;
        }
    case GAME_MAP_KEI_RESCUE:
    case GAME_MAP_SHADOW_PURSUIT:
        InitRain(0);
        break;
    case GAME_MAP_TODA_WAR_CAMP:
        InitRain(1);
        break;
    case GAME_MAP_TRAINING_VILLAGE:
    case GAME_MAP_NINJA_VILLAGE_RAID:
        scroll = CreateTextureScrollEffect();
        ConfigureMapWaterLayer(scroll, 0, 960, -4);
        scroll = CreateTextureScrollEffect();
        ConfigureMapWaterLayer(scroll, 64, 976, -8);
        break;
    case GAME_MAP_CHERRY_TREE_HILL:
        scroll = CreateTextureScrollEffect();
        ConfigureMapWaterLayer(scroll, 0, 960, -4);
        scroll = CreateTextureScrollEffect();
        ConfigureMapWaterLayer(scroll, 64, 976, -4);
        break;
    case GAME_MAP_DEMON_MOUNTAIN:
        scroll = CreateTextureScrollEffect();
        ConfigureMapWaterLayer(scroll, 0, 960, -4);
        scroll = CreateTextureScrollEffect();
        ConfigureMapWaterLayer(scroll, 64, 976, -12);
        break;
    case GAME_MAP_KANSEN_CAVERNS:
        scroll = CreateTextureScrollEffect();
        ConfigureMapWaterLayer(scroll, 0, 960, -4);
        scroll = CreateTextureScrollEffect();
        ConfigureMapWaterLayer(scroll, 64, 976, -12);
        break;
    case GAME_MAP_BAMBOO_FOREST:
        scroll = CreateTextureScrollEffect();
        ConfigureMapWaterLayer(scroll, 0, 960, -1);
        scroll = CreateTextureScrollEffect();
        ConfigureMapWaterLayer(scroll, 64, 976, -3);
        break;
    }
}
