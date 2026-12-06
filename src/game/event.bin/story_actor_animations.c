#include "story.h"

/* The interval ending at StoryMapRegions holds 32 pointers, agreeing with
 * the actor-indexed face arrays. The script's actor count remains unchecked. */
StoryAnimationBlock *StoryActorAnimations[STORY_ACTOR_ANIMATION_CAPACITY] = {0};
