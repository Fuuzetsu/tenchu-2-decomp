#include "story_playback.h"

void StepStoryPresentation(int frame)
{
    unsigned int portrait;

    switch ((short)(StoryFade.kind - STORY_FADE_IN)) {
    case STORY_FADE_IN - STORY_FADE_IN:
    case STORY_WHITE_IN - STORY_FADE_IN:
        if (StoryFade.elapsed++ > StoryFade.duration)
            StoryFade.kind = STORY_SCREEN_NONE;
        break;
    case STORY_FADE_OUT - STORY_FADE_IN:
    case STORY_WHITE_OUT - STORY_FADE_IN:
        if (StoryFade.elapsed++ > StoryFade.duration)
            StoryFade.elapsed = StoryFade.duration;
        break;
    case STORY_SCREEN_CLEAR - STORY_FADE_IN:
        StoryFade.elapsed = 0;
        StoryFade.kind = STORY_SCREEN_NONE;
        break;
    }
    for (portrait = 0; portrait < STORY_PORTRAIT_DRAW_COUNT; portrait++) {
        if (StoryPortraitStates[portrait]) {
            StoryPortraitStates[portrait]++;
            if (StoryPortraitStates[portrait] > STORY_PORTRAIT_LAST_FRAME)
                StoryPortraitStates[portrait] = 0;
        }
    }
}
