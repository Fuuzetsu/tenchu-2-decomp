#include "story_playback.h"

unsigned long *ExpandStoryGlyph(unsigned char *glyph)
{
    unsigned char *pixels = (unsigned char *)StoryGlyphPixels;
    unsigned int bits;
    int byte, pair;

    for (byte = 0; byte < 30; byte++) {
        bits = *glyph++;
        for (pair = 3; pair >= 0; pair--) {
            *pixels++ = ((bits & 128) >> 7) + ((bits & 64) >> 2);
            bits <<= 2;
        }
    }
    StoryGlyphPixels[31] = 0;
    StoryGlyphPixels[30] = 0;
    return StoryGlyphPixels;
}
