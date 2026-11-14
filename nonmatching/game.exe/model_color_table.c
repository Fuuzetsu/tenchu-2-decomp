#include "model.h"

void *memcpy(void *target, const void *source, unsigned int bytes);

unsigned int *SetModelColors(short bank, unsigned char *rgb)
{
    unsigned int *colors = ModelColorTables[bank];
    short index;

    CurrentModelColors = colors;
    if (rgb)
    {
        for (index = 0; index < 256; index += 2)
        {
            colors[index] = (rgb[2] << 16) | (rgb[1] << 8) | rgb[0];
            colors[index + 1] = (rgb[5] << 16) | (rgb[4] << 8) | rgb[3];
            rgb += 6;
        }
    }
    else
    {
        for (index = 0; index < 256; index++)
            colors[index] = index * 0x10101;
    }
    memcpy(SavedModelColorTables, ModelColorTables, sizeof(ModelColorTables));
    return CurrentModelColors;
}
