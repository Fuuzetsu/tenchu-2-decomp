#ifndef TENCHU2_WEATHER_H
#define TENCHU2_WEATHER_H

#include "effect.h"

typedef struct WeatherBlock {
    EffectPosition position[16];
    EffectPosition velocity;
    unsigned char color[3], pad;
    unsigned char unknownD0[12];
    short time[16];
} WeatherBlock;

extern WeatherBlock *WeatherBlocks;
extern short WeatherBlockCount, WeatherStride, WeatherThunderMode;
extern short ThunderTime, ThunderDelay;
extern void (*WeatherDraw)(void);
extern GsSPRITE RainSplashSprite, SnowSprite;

int InitRain(short thunder);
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
