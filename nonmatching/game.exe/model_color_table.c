#include "model.h"

void *memcpy(void *target, const void *source, unsigned int bytes);

/* Both loops and the backup copy agree; the original retains an unused
 * 32-byte frame that this draft does not explain. */
unsigned int *SetModelColors(short bank, unsigned char *rgb)
{
    short index;

    CurrentModelColors = ModelColorTables[bank];
    if (rgb)
    {
        unsigned int *colors;
        unsigned char *source = rgb;
        for (index = 0, colors = CurrentModelColors; index < 256; index += 2)
        {
            colors[index] = (source[2] << 16) | (source[1] << 8) | source[0];
            colors[index + 1] = (source[5] << 16) | (source[4] << 8) | source[3];
            source += 6;
        }
    }
    else
    {
        unsigned int *colors;
        for (index = 0, colors = CurrentModelColors; index < 256; index++)
            colors[index] = index * 0x10101;
    }
    memcpy(SavedModelColorTables, ModelColorTables, sizeof(ModelColorTables));
    return CurrentModelColors;
}
