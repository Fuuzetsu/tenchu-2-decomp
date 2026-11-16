#include "story_playback.h"

void StepStoryPresentation(int frame)
{
    unsigned int portrait;

    switch ((short)(StoryFade.kind - 5)) {
    case 0:
    case 2:
        if (StoryFade.elapsed++ > StoryFade.duration)
            StoryFade.kind = 0;
        break;
    case 1:
    case 3:
        if (StoryFade.elapsed++ > StoryFade.duration)
            StoryFade.elapsed = StoryFade.duration;
        break;
    case 5:
        StoryFade.elapsed = 0;
        StoryFade.kind = 0;
        break;
    }
    for (portrait = 0; portrait < 7; portrait++) {
        if (StoryPortraitStates[portrait]) {
            StoryPortraitStates[portrait]++;
            if (StoryPortraitStates[portrait] > 90)
                StoryPortraitStates[portrait] = 0;
        }
    }
}
