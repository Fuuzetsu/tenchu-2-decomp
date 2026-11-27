#ifndef TENCHU2_MISSION_TRAINING_H
#define TENCHU2_MISSION_TRAINING_H

#include "mission_scenario.h"

/* Table commands remain signed shorts; completed courses retain command -1
 * until the player leaves the course bounds. */
enum TrainingCommand {
    TRAINING_COMPLETE = -1,
    TRAINING_REACH_TARGET = 1,
    TRAINING_REACH_NEXT_TARGET,
    TRAINING_PERFORM_ACTION,
    TRAINING_PERFORM_ACTION_RANGE,
    TRAINING_DEFEAT_GUARDS,
    TRAINING_THROW_SHURIKEN,
    TRAINING_WALL_CAMERA,
    TRAINING_LEAVE_UNDERWATER_ACTIONS,
    TRAINING_SELECT_SHURIKEN,
    TRAINING_LOOK_AND_LISTEN
};

enum TrainingCourseKind {
    TRAINING_MOVEMENT_COURSE,
    TRAINING_SWIMMING_COURSE,
    TRAINING_SHURIKEN_COURSE,
    TRAINING_COMBAT_COURSE
};

typedef struct TrainingLesson {
    short x, y, z, radius;
    unsigned char image, lines, voice, repetitions;
    short command, action;
} TrainingLesson;

typedef struct TrainingBounds {
    short left, right, back, front;
} TrainingBounds;

typedef struct TrainingPulse {
    short angle, brightness;
} TrainingPulse;

extern TrainingLesson TrainingLessons[27], *CurrentTrainingLesson, *TrainingTarget;
extern short TrainingCourseStarts[4], TrainingVoice, TrainingCourse;
extern short TrainingRepetitions, TrainingPreviousCamera;
extern TrainingBounds TrainingCourseBounds[4];
extern GsSPRITE *TrainingSprites[2], *TrainingCaption;
extern ModelInstance *TrainingMarker;
extern TrainingPulse TrainingPulses[5];
extern char TrainingMarkerPath[], TrainingImagePath[];
extern char TrainingRikimaruImagePath[], TrainingAyameImagePath[];
extern char TrainingAudioPath[];

#endif
