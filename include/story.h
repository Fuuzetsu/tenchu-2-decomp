#ifndef TENCHU2_STORY_H
#define TENCHU2_STORY_H

#include "map_model.h"
#include "graphics.h"
#include "audio.h"

enum {
    STORY_FACE_ACTOR_COUNT = 32,
    STORY_ACTOR_ANIMATION_CAPACITY = STORY_FACE_ACTOR_COUNT,
    STORY_JOINT_TRACK_COUNT = 20,
    STORY_ATTACHMENT_COUNT = 5,
    STORY_PICTURE_COUNT = 8,
    /* Eight stored sprite/state slots; presentation visits only seven. */
    STORY_PORTRAIT_DRAW_COUNT = 7,
    STORY_PORTRAIT_CAPACITY = 8,
    STORY_PORTRAIT_STATE_COUNT = STORY_PORTRAIT_CAPACITY,
    STORY_CHARACTER_TEXTURE_SLOTS = 6,
    STORY_SPRITE_SLOTS = 4
};

enum StoryMotionFlags {
    STORY_FRAME_MASK = 0x1fff,
    STORY_KEY_LINEAR_SHIFT = 13,
    STORY_KEY_LINEAR = 1 << STORY_KEY_LINEAR_SHIFT,
    STORY_KEY_SCALE_SHIFT = 14,
    STORY_SPLINE_FRAME_LIMIT = 64
};

enum StoryFaceAnimationFlags {
    STORY_FACE_ANIMATION_ACTIVE = 0x80,
    STORY_FACE_ANIMATION_PHASE_MASK = 0x7f
};

/* EVT offsets are relative to the beginning of this header. */
typedef struct StoryScriptHeader {
    int actor_count;
    int unknown04; /* Varies in shipped EVT headers; playback does not read it. */
    int duration, map;
    XaTrack audio;
    MapBounds bounds;
    union {
        short pictures[STORY_PICTURE_COUNT]; /* The scan overlaps the caption offset. */
        struct {
            short pictures[6];
            unsigned int caption_offset;
        } captions;
    } display;
    unsigned int portrait_offset, region_offset, attachment_offset;
    unsigned int expression_offset, effect_offset;
    unsigned int animation_offset[1];
} StoryScriptHeader;

extern StoryScriptHeader *StoryScript;
extern MapBounds *StoryMapRegions;
extern int StoryFrame;
extern short StoryPaused;

typedef struct StoryMotionKey {
    /* Position keys hold displacement; rotation keys hold absolute angles. */
    short x, y, z;
    /* Frame in bits 0..12, linear interpolation in bit 13, position scale in 14..15. */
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
    /* Uninterpreted EVT word; loading and spline updates leave it untouched. */
    unsigned int unknown08;
    StoryMotionKey *position;
    StoryMotionKey *rotation[1];
} StoryAnimation;

typedef struct StoryAnimationBlock {
    unsigned int size;
    int origin[3];
    StoryAnimation animation;
} StoryAnimationBlock;

typedef struct StoryFaceState {
    unsigned int channels, animation;
} StoryFaceState;

typedef struct StoryMotion {
    VECTOR previous;
    int position[3];
    StorySplineControl control[STORY_JOINT_TRACK_COUNT + 1]; /* root, then joints */
    union {
        ModelInstance *model;
        GsSPRITE *sprite;
    } visual;
    ModelInstance *attachments[STORY_ATTACHMENT_COUNT];
    StoryAnimation *animation;
    unsigned int unknown1dc; /* Actor load clears it; motion/drawing do not read it. */
    int model_id;
    short shadow_size, is_sprite;
} StoryMotion;

extern StoryMotion StoryCameraMotion;
extern StoryMotion *StoryActorMotions;
extern StoryAnimationBlock *StoryCameraAnimation;
extern StoryAnimationBlock *StoryActorAnimations[STORY_ACTOR_ANIMATION_CAPACITY];
extern StoryFaceState StoryFaceStates[STORY_FACE_ACTOR_COUNT];
struct StoryExpression;
struct StoryEffectCommand;
extern struct StoryExpression *StoryExpressionCursor;
extern struct StoryEffectCommand *StoryEffectCursor;

void ResetStoryMotion(void);
void UpdateStoryCamera(int frame);
void UpdateStoryActors(int frame, int draw);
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
