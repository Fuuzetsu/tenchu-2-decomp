#include "story_playback.h"

/* LoadStoryScript replaces the first track; the zero end time terminates lookup. */
XaTrack StoryAudioTracks[2] = {
    {201, 0, 3, 0x0422, 0x0437},
    {0, 0, 0, 0, 0}
};

/* Indexed by CurrentMap when the next sequence is the mission-results screen.
 * Keep the retained twenty-fifth entry even though map data has 24 maps. */
short StoryResultsFadeDurations[25] = {
    48, 64, 48, 64, 48, 64, 64, 64, 64, 48, 48, 48, 48,
    48, 48, 48, 48, 64, 64, 64, 48, 64, 64, 64, 64
};

unsigned int StoryTintColor = 0;
short StoryMapVisible = 1;
short StoryResetHold = 0;
