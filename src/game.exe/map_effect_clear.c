#include "weather.h"
#include "mission_state.h"

void ClearMapEffects(short map)
{
    switch (map) {
    case GAME_MAP_TRAINING_VILLAGE:
    case GAME_MAP_KEI_RESCUE:
    case GAME_MAP_SHADOW_PURSUIT:
    case 7:
    case GAME_MAP_TODA_WAR_CAMP:
    case GAME_MAP_TEMPLE_OF_DREAMS:
        ClearWeather();
        break;
    }
}
