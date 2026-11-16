#ifndef TENCHU2_MISSION_TRAINING_H
#define TENCHU2_MISSION_TRAINING_H

#include "mission_scenario.h"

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
