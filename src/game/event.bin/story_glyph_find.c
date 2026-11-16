#include "story_playback.h"

unsigned char *FindStoryGlyph(unsigned short code)
{
    int index = 0;
    unsigned short current;

    while ((current = StoryCustomGlyphs[index].code) != 0) {
        if (code == current)
            break;
        index++;
    }
    return StoryCustomGlyphs[index].bits;
}
