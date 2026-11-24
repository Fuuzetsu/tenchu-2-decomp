#include "model.h"

void *memcpy(void *target, const void *source, unsigned int bytes);

void SetModelColorEffect(int mode)
{
    int index;
    int blue, low;

    if (ModelColorEffect != mode)
    {
        if (mode)
        {
            memcpy(SavedModelColorTables, ModelColorTables, sizeof(ModelColorTables));
            for (index = 0; index < 256; index++)
            {
#ifdef TRIAL_MODEL_BLUE_WRAP
                /* Trial wraps the channel and replaces a wrapped zero with 255. */
                blue = ((ModelColorTables[0][index] & 0xff0000) + 0x200000) & 0xff0000;
                low = ModelColorTables[0][index] & 0xffff;
                ModelColorTables[0][index] = low | (blue ? blue : 0xff0000);
                ModelColorTables[1][index] = ModelColorTables[0][index];
#else
                blue = (ModelColorTables[0][index] & 0xff0000) + 0x200000;
                low = ModelColorTables[0][index] & 0xffff;
                if (blue > 0xf70000)
                    blue = 0xf70000;
                ModelColorTables[1][index] = ModelColorTables[0][index] = low | blue;
#endif
            }
            ModelColorEffect = mode;
            return;
        }
        else
            memcpy(ModelColorTables, SavedModelColorTables, sizeof(ModelColorTables));
        ModelColorEffect = mode;
    }
}
