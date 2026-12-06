#include "story_playback.h"

/* The eight-slot extent agrees with the separate state array. Presentation
 * still draws and ages only the first seven slots. Loading is unchecked. */
GsSPRITE StoryPortraitSprites[STORY_PORTRAIT_CAPACITY] = {0};
