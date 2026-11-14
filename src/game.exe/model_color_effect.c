#include "model.h"

void *memcpy(void *target, const void *source, unsigned int bytes);

void SetModelColorEffect(int mode)
{
    int index;
    int low, blue;

    if (ModelColorEffect != mode)
    {
        if (mode)
        {
            memcpy(SavedModelColorTables, ModelColorTables, sizeof(ModelColorTables));
            for (index = 0; index < 256; index++)
            {
                blue = (ModelColorTables[0][index] & 0xff0000) + 0x200000;
                low = ModelColorTables[0][index] & 0xffff;
                if (blue > 0xf70000)
                    blue = 0xf70000;
                ModelColorTables[1][index] = ModelColorTables[0][index] = low | blue;
            }
            ModelColorEffect = mode;
            return;
        }
        else
            memcpy(ModelColorTables, SavedModelColorTables, sizeof(ModelColorTables));
        ModelColorEffect = mode;
    }
}

