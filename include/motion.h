#ifndef TENCHU2_MOTION_H
#define TENCHU2_MOTION_H

#include "model.h"

typedef struct MotionKey {
    short x, y, z, time;
} MotionKey;

typedef struct MotionData {
    short id, time, part_count, blend;
    short forward_speed, side_speed;
    MotionKey *position;
    MotionKey *rotation[1];
} MotionData;

typedef struct MotionRegistry {
    short action, clip_id; /* Actor/menu action key, then the MotionData.id. */
    MotionData *motion;
} MotionRegistry;

typedef struct SplineControl {
    MotionKey *key;
    SVECTOR start_tangent; /* pad holds the motion duration */
    SVECTOR end_tangent;
} SplineControl;

enum {
    SPLINE_FRACTION_SCALE = 32,
    SPLINE_BASIS_ROWS = SPLINE_FRACTION_SCALE + 1,
    /* Overlay's local backup: root plus twenty joints, with no runtime bound. */
    MOTION_OVERLAY_CONTROL_COUNT = 21
};

/* Four signed 12-bit-fraction weights; the last halfword is not padding. */
typedef struct SplineBasisRow {
    short start_position, end_position, start_tangent, end_tangent;
} SplineBasisRow;

/* Bit zero drives both root translation and part zero's rotation. Other low
 * bits select their corresponding rotation parts. ActiveMotion also clears
 * root X/Z when bit 31 is clear; SweepMotion and HoldMotion do not. */
#define MOTION_MASK_ROOT 1U
#define MOTION_MASK_ROOT_XZ 0x80000000U
#define MOTION_MASK_ALL 0xffffffffU
#define MOTION_MASK_NO_ROOT (MOTION_MASK_ALL & ~MOTION_MASK_ROOT)

enum MotionLoopState {
    MOTION_LOOP_STATIC_POSE = -2,
    MOTION_LOOP_STOPPED = -1,
    MOTION_LOOP_CORPSE = -32768
};

enum { MOTION_ACTION_RESTART = -1 };

typedef struct MotionManager {
    short action;
    short count; /* Current frame; negative frames blend into the first pose. */
    /* Completed cycles, or a negative stop state/timer owned by the actor. */
    short loop;
    short part_count;
    unsigned int mask;
    MotionData *motion;
    ModelInstance *model;
    MotionRegistry *registry;
    SplineControl *control;
} MotionManager;

extern MotionData **MotionLibrary;
extern MotionRegistry *CommonMotionRegistry;
extern MotionRegistry CommonMotionRegistrations[];
extern char MotionFileFormat[], MotionDirectory[];
extern const unsigned char MotionFilePrefixes[];

void LoadMotion(short character, short stage);
MotionRegistry *SetupMotionRegist(MotionRegistry *registry);
void SetupMotionManager(MotionManager *manager, MotionRegistry *registry, ModelInstance *model);
short UpdateMotion(MotionManager *manager, short action);
short OverlayMotion(MotionManager *manager, short action, unsigned int mask);
short PlayMotion(MotionManager *manager, short skip_pose);
void SweepMotion(MotionManager *manager);
void HoldMotion(MotionManager *manager);
void ActiveMotion(MotionManager *manager);
void UpdateSplineControl(SplineControl *control);
void GetSpline(SVECTOR *vector, SplineControl *control, short count);
void EvaluateSpline(SVECTOR *vector, SplineControl *control, SplineBasisRow *basis);
extern SplineBasisRow SplineBasis[SPLINE_BASIS_ROWS];

#endif
