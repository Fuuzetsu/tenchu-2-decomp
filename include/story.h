#ifndef TENCHU2_STORY_H
#define TENCHU2_STORY_H

#include "map_model.h"
#include "graphics.h"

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

/* Header at animation-block + 16, after its size and three-word origin. */
typedef struct StoryAnimation {
    short model;
    unsigned short flags;
    short part_count, texture_model;
    unsigned int unknown08;
    StoryMotionKey *position;
    StoryMotionKey *rotation[1];
} StoryAnimation;

typedef struct StoryMotion {
    VECTOR previous;
    int position[3];
    StorySplineControl control[21]; /* root, then twenty joint/angle tracks */
    union {
        ModelInstance *model;
        GsSPRITE *sprite;
    } visual;
    ModelInstance *attachments[5];
    StoryAnimation *animation;
    unsigned int unknown1dc;
    int model_id;
    short shadow_size, is_sprite;
} StoryMotion;

void UpdateStoryActorMotion(StoryMotion *motion, int frame);
void HoldStoryActorMotion(StoryMotion *motion, int frame);
void UpdateStorySpriteMotion(StoryMotion *motion, int frame);
void HoldStorySpriteMotion(StoryMotion *motion, int frame);

/* Interpolation forwards this option; the tangent routines do not read it. */
void UpdateStoryPositionSpline(StorySplineControl *control, int option);
void UpdateStoryRotationSpline(StorySplineControl *control, int option);
short GetStoryRotation(SVECTOR *vector, StorySplineControl *control, short frame, int option);
int GetStoryPosition(VECTOR *vector, StorySplineControl *control, short frame, int option);

#endif
