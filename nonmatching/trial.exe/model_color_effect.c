#include "model.h"

void *memcpy(void *target, const void *source, unsigned int bytes);

void SetModelColorEffect(int mode)
{
    unsigned int *color;
    int blue, low;

    if (ModelColorEffect != mode)
    {
        if (mode)
        {
            memcpy(SavedModelColorTables, ModelColorTables, sizeof(ModelColorTables));
            color = ModelColorTables[0];
            do
            {
                blue = ((*color & 0xff0000) + 0x200000) & 0xff0000;
                low = *color & 0xffff;
                *color = low | (blue ? blue : 0xff0000);
                color[256] = *color;
                color++;
            } while ((int)color < (int)ModelColorTables[1]);
            ModelColorEffect = mode;
            return;
        }
        else
            memcpy(ModelColorTables, SavedModelColorTables, sizeof(ModelColorTables));
        ModelColorEffect = mode;
    }
}
