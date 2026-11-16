#ifndef TENCHU2_STORY_H
#define TENCHU2_STORY_H

#include "map_model.h"

/* Reviewed EVT header prefix; animation/command offsets follow this region. */
typedef struct StoryScriptHeader {
    int actor_count, unknown04, duration, map;
    unsigned char audio[8];
    MapBounds bounds;
} StoryScriptHeader;

extern StoryScriptHeader *StoryScript;
extern MapBounds *StoryMapRegions;

typedef struct StoryMotionKey {
    short x, y, z;
    unsigned short flags;
} StoryMotionKey;

typedef struct StorySplineControl {
    StoryMotionKey *key;
    SVECTOR start_tangent; /* pad holds the track duration */
    SVECTOR end_tangent;
} StorySplineControl;

void UpdateStoryPositionSpline(StorySplineControl *control);
void UpdateStoryRotationSpline(StorySplineControl *control);

#endif
