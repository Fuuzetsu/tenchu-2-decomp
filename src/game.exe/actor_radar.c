#include "actor_ai.h"

int GetActorRadarValue(int range, int distance)
{
    int value;

    if (distance == ACTOR_RADAR_DISTANCE_NONE)
        value = ACTOR_RADAR_HIDDEN;
    else if (distance == 0)
        value = ACTOR_RADAR_COMBAT;
    else if (distance < -range)
        value = ACTOR_RADAR_ALERTED;
    else if (distance < 0)
        value = ACTOR_RADAR_SUSPICIOUS;
    else if (distance < range)
    {
        value = (range - distance) * 100 / range;
        value = value ? value : ACTOR_RADAR_HIDDEN;
    }
    else
        value = ACTOR_RADAR_HIDDEN;
    return value;
}
