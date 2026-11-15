#include "effect.h"

void DrawBloodEffect(Effect *effect)
{
    SurfaceEffect *blood = (SurfaceEffect *)effect->data;
    int alive = 0;
    int i;

    for (i = 0; i < 4; i++)
    {
        if (blood->age[i]++ < blood->lifetime)
        {
            alive++;
            if (blood->age[i] >= 0)
            {
                switch (blood->contact[i])
                {
                case BLOOD_WALL:
                    DrawWallBlood(blood, i);
                    break;
                case BLOOD_GROUND:
                    DrawGroundBlood(blood, i);
                    break;
                case BLOOD_WATER:
                    DrawWaterBlood(blood, i);
                    break;
                case BLOOD_SUBMERGED:
                    DrawSubmergedBlood(blood, i);
                    break;
                default:
                    DrawAirborneBlood(blood, i);
                    break;
                }
            }
        }
    }
    if (!alive)
        RemoveEffect(effect);
}
