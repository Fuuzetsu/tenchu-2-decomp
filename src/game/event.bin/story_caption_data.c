#include "story_playback.h"

short StoryCaptionGlyphCounts[2] = {0, 0};
short StoryCaptionPage = 0;
short StoryCaptionRemaining = 0;

/* The alternate pages start 128 VRAM words apart, but each region is 256
 * words wide. Preserve that overlap and the original unclipped glyph cursor. */
RECT StoryCaptionRegions[2] = {
    {0, 480, 256, 16},
    {128, 480, 256, 16}
};
