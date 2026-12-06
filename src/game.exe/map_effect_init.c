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
    scroll->interval = 0;
    scroll->unknown15 = 0;
}

void InitMapEffects(short map)
{
    TextureScrollEffect *scroll;

    switch (map) {
    case 15:
        if (CurrentResource != 16) {
            InitSnow(0);
            break;
        }
    case 5:
    case 6:
        InitRain(0);
        break;
    case 8:
        InitRain(1);
        break;
    case 0:
    case 17:
        scroll = CreateTextureScrollEffect();
        ConfigureMapWaterLayer(scroll, 0, 960, -4);
        scroll = CreateTextureScrollEffect();
        ConfigureMapWaterLayer(scroll, 64, 976, -8);
        break;
    case 16:
        scroll = CreateTextureScrollEffect();
        ConfigureMapWaterLayer(scroll, 0, 960, -4);
        scroll = CreateTextureScrollEffect();
        ConfigureMapWaterLayer(scroll, 64, 976, -4);
        break;
    case 9:
        scroll = CreateTextureScrollEffect();
        ConfigureMapWaterLayer(scroll, 0, 960, -4);
        scroll = CreateTextureScrollEffect();
        ConfigureMapWaterLayer(scroll, 64, 976, -12);
        break;
    case 19:
        scroll = CreateTextureScrollEffect();
        ConfigureMapWaterLayer(scroll, 0, 960, -4);
        scroll = CreateTextureScrollEffect();
        ConfigureMapWaterLayer(scroll, 64, 976, -12);
        break;
    case 18:
        scroll = CreateTextureScrollEffect();
        ConfigureMapWaterLayer(scroll, 0, 960, -1);
        scroll = CreateTextureScrollEffect();
        ConfigureMapWaterLayer(scroll, 64, 976, -3);
        break;
    }
}
