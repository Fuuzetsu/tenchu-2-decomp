#include "story_playback.h"

void DecodeStoryFaceImage(unsigned long *data, GsIMAGE *image, int texture_slot)
{
    int block = *data++;

    /* Face patches retain the shared descriptor's mode and palette geometry. */
    if (block & 8) {
        block = *data;
        image->clut = data + 3;
        data += block >> 2;
    }
    data++;
    image->px = ((short *)data)[0];
    image->py = ((short *)data)[1];
    image->pw = ((unsigned short *)data)[2];
    image->ph = ((unsigned short *)data)[3];
    image->pixel = data + 2;
    if (texture_slot >= 0) {
        image->px += StoryTextureRegions[texture_slot].x;
        image->py += StoryTextureRegions[texture_slot].y;
    }
}
