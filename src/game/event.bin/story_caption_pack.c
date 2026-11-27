#include "story_playback.h"

int PackStoryCaption(unsigned char *text)
{
    unsigned int code;

    StoryCaptionPage ^= 1;
    StoryCaptionGlyphCounts[StoryCaptionPage] = 0;
    while (*text >= 32) {
        code = *text++ << 8;
        UploadStoryGlyph(*text++ | code);
    }
    return 0;
}
