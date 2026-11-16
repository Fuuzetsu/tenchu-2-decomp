#ifndef TENCHU2_STORY_PLAYBACK_H
#define TENCHU2_STORY_PLAYBACK_H

#include "story_resource.h"

extern int StoryFaceUploadCount;
extern short StoryMapVisible, StoryResetHold;
extern unsigned short StoryPictureDuration, StoryPictureRemaining;
extern short StoryCaptionRemaining;
extern short StoryResultsFadeDurations[];
extern GsSPRITE StoryPictureSprite;

void UpdateStoryCommands(int frame);
void DrawStoryPresentation(int frame);
void StepStoryPresentation(int frame);
void UpdateStoryFaces(int frame);

#endif
