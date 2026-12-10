#ifndef TENCHU2_WEATHER_H
#define TENCHU2_WEATHER_H

#include "effect.h"

enum {
    WEATHER_PARTICLES_PER_BLOCK = 16,
    WEATHER_BASE_BLOCK_COUNT = 8
};

typedef struct WeatherBlock {
    EffectPosition position[WEATHER_PARTICLES_PER_BLOCK];
    EffectPosition velocity;
    unsigned char color[3], pad;
    /* Rain/snow setup, reset and drawing do not access this span. */
    unsigned char unknownD0[12];
    short time[WEATHER_PARTICLES_PER_BLOCK];
} WeatherBlock;

extern WeatherBlock *WeatherBlocks;
/* Density advances only the loop counter; the storage pointer advances by one. */
extern short WeatherBlockCount, WeatherCountStep, WeatherThunderMode;
extern short ThunderTime, ThunderDelay;
extern void (*WeatherDraw)(void);
extern GsSPRITE RainSplashSprite, SnowSprite;

int InitRain(int thunder_mode);
int InitSnow(int density);
void SetRainDensity(int density);
void SetSnowDensity(int density);
void EnableWeather(void);
void DisableWeather(void);
void ClearWeather(void);
void UpdateThunder(void);
void DrawRain(void);
void DrawSnow(void);
void ResetRainBlock(WeatherBlock *block, int delay);
void ResetSnowBlock(WeatherBlock *block, int delay);

#endif
