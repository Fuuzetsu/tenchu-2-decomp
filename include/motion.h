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
    short action, id;
    MotionData *motion;
} MotionRegistry;

typedef struct SplineControl {
    MotionKey *key;
    SVECTOR start_tangent; /* pad holds the motion duration */
    SVECTOR end_tangent;
} SplineControl;

typedef struct MotionManager {
    short action, count, loop, part_count;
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
void EvaluateSpline(SVECTOR *vector, SplineControl *control, SVECTOR *basis);
extern SVECTOR SplineBasis[33];

#endif
