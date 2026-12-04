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
            for (index = 0; index < MODEL_COLOR_COUNT; index++)
            {
#ifdef TRIAL_MODEL_BLUE_WRAP
                /* Trial wraps the channel and replaces a wrapped zero with 255. */
                blue = ((ModelColorTables[MODEL_COLOR_OBJECTS][index] & 0xff0000) + 0x200000) & 0xff0000;
                low = ModelColorTables[MODEL_COLOR_OBJECTS][index] & 0xffff;
                ModelColorTables[MODEL_COLOR_OBJECTS][index] = low | (blue ? blue : 0xff0000);
                ModelColorTables[MODEL_COLOR_WORLD][index] = ModelColorTables[MODEL_COLOR_OBJECTS][index];
#else
                blue = (ModelColorTables[MODEL_COLOR_OBJECTS][index] & 0xff0000) + 0x200000;
                low = ModelColorTables[MODEL_COLOR_OBJECTS][index] & 0xffff;
                if (blue > 0xf70000)
                    blue = 0xf70000;
                ModelColorTables[MODEL_COLOR_WORLD][index] = ModelColorTables[MODEL_COLOR_OBJECTS][index] = low | blue;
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
