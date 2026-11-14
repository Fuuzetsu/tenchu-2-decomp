#include "actor_ai.h"

int GetActorRadarValue(int range, int distance)
{
    int value;

    if (distance == 0x7fffffff)
        value = -32768;
    else if (distance == 0)
        value = -1;
    else if (distance < -range)
        value = -2;
    else if (distance < 0)
        value = 0;
    else if (distance < range)
    {
        value = (range - distance) * 100 / range;
        value = value ? value : -32768;
    }
    else
        value = -32768;
    return value;
}
