#include "story_playback.h"

/* Thirty input bytes expand into 120 bytes; the final two words clear row sixteen. */
unsigned long StoryGlyphPixels[32] = {0};
