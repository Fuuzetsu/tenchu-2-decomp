#include "weather.h"
#include "screen_effect.h"
#include "audio.h"

int rand(void);

void EnableWeather(void)
{
    WeatherEnabled = 1;
}

void DisableWeather(void)
{
    WeatherEnabled = 0;
}

void ClearWeather(void)
{
    WeatherEnabled = 0;
    WeatherBlocks = 0;
}

void UpdateThunder(void)
{
    if (!ThunderTime)
    {
        if ((rand() & 255) == 0)
        {
            DrawPatternedScreenBlend(128, SCREEN_BLEND_UNIFORM, 1, 4);
            ThunderDelay = rand() & 31;
            ThunderTime = ThunderDelay + 4;
        }
    }
    else
    {
        ThunderTime--;
        if (ThunderTime >= ThunderDelay)
            DrawPatternedScreenBlend((short)((ThunderTime - ThunderDelay) * 32),
                                    SCREEN_BLEND_UNIFORM, 1, 4);
        else if (!ThunderTime)
            PlaySoundEffect(43, 127);
    }
}
