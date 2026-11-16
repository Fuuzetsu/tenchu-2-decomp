#include "story_playback.h"

void PrepareStoryCaption(void)
{
    PackStoryCaption(StoryCaptionCursor);
    while (*StoryCaptionCursor >= 32)
        StoryCaptionCursor += 2;
    StoryCaptionCursor += 2;
}
