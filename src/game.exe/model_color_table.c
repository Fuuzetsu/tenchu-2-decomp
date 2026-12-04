#include "model.h"

void *memcpy(void *target, const void *source, unsigned int bytes);

unsigned int *SetModelColors(short bank, unsigned char *rgb)
{
    /* The leaf function reserves 32 bytes without accessing them.
     * The original local type and purpose are unknown. */
    unsigned char unused_stack[32];
    short index;

    CurrentModelColors = ModelColorTables[bank];
    if (rgb)
    {
        unsigned int *colors;
        unsigned char *source = rgb;
        for (index = 0, colors = CurrentModelColors; index < MODEL_COLOR_COUNT; index += 2)
        {
            colors[index] = (source[2] << 16) | (source[1] << 8) | source[0];
            colors[index + 1] = (source[5] << 16) | (source[4] << 8) | source[3];
            source += 6;
        }
    }
    else
    {
        unsigned int *colors;
        for (index = 0, colors = CurrentModelColors; index < MODEL_COLOR_COUNT; index++)
            colors[index] = index * 0x10101;
    }
    memcpy(SavedModelColorTables, ModelColorTables, sizeof(ModelColorTables));
    return CurrentModelColors;
}
