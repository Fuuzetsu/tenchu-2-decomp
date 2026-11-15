#include "actor.h"
#include "texture_effect.h"
#include "weather.h"

#define WaterLayer(target_y_value, buffer, speed) \
    scroll = CreateTextureScrollEffect(); \
    scroll->rectangle.x = 0; \
    scroll->rectangle.y = 0; \
    scroll->rectangle.w = 16; \
    scroll->rectangle.h = 64; \
    scroll->target_x = 384; \
    scroll->target_y = (target_y_value); \
    scroll->buffer_x = (buffer); \
    scroll->buffer_y = 256; \
    scroll->step_x = 0; \
    scroll->step_y = (speed); \
    scroll->unknown14 = 0; \
    scroll->interval = 0; \
    scroll->unknown15 = 0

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
        WaterLayer(0, 960, -4);
        WaterLayer(64, 976, -8);
        break;
    case 16:
        WaterLayer(0, 960, -4);
        WaterLayer(64, 976, -4);
        break;
    case 9:
        WaterLayer(0, 960, -4);
        WaterLayer(64, 976, -12);
        break;
    case 19:
        WaterLayer(0, 960, -4);
        WaterLayer(64, 976, -12);
        break;
    case 18:
        WaterLayer(0, 960, -1);
        WaterLayer(64, 976, -3);
        break;
    }
}
