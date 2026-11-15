#include "weather.h"

void ClearMapEffects(short map)
{
    switch (map) {
    case 0:
    case 5:
    case 6:
    case 7:
    case 8:
    case 15:
        ClearWeather();
        break;
    }
}
