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

/* Interpolation forwards this option; the tangent routines do not read it. */
void UpdateStoryPositionSpline(StorySplineControl *control, int option);
void UpdateStoryRotationSpline(StorySplineControl *control, int option);
short GetStoryRotation(SVECTOR *vector, StorySplineControl *control, short frame, int option);
int GetStoryPosition(VECTOR *vector, StorySplineControl *control, short frame, int option);

#endif
