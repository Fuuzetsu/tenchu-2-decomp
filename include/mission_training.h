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
    TRAINING_COMBAT_COURSE,
    TRAINING_COURSE_COUNT
};

enum TrainingCaptionSheet {
    TRAINING_CAPTIONS_COMMON,
    TRAINING_CAPTIONS_CHARACTER,
    TRAINING_CAPTION_SHEET_COUNT
};

enum {
    TRAINING_LESSON_COUNT = 27,
    TRAINING_COMMON_CAPTION_ROWS = 18,
    TRAINING_CHARACTER_CAPTION_ROWS = 7,
    TRAINING_GRID_SCALE = 1000,
    TRAINING_MARKER_HEIGHT = 2500,
    TRAINING_PULSE_COUNT = 5,
    TRAINING_PULSE_ANGLE_STEP = 50,
    TRAINING_MARKER_TURN_STEP = 30,
    /* The combat course resets and counts this hanyo-model guard kind. */
    TRAINING_GUARD_KIND = 0x5f,
    TRAINING_VOICE_TRACK_BASE = 7,
    TRAINING_SHURIKEN_REMINDER_TRACK = 19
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

extern TrainingLesson TrainingLessons[TRAINING_LESSON_COUNT];
extern TrainingLesson *CurrentTrainingLesson, *TrainingTarget;
extern short TrainingCourseStarts[TRAINING_COURSE_COUNT], TrainingVoice, TrainingCourse;
extern short TrainingRepetitions, TrainingPreviousCamera;
extern TrainingBounds TrainingCourseBounds[TRAINING_COURSE_COUNT];
extern GsSPRITE *TrainingSprites[TRAINING_CAPTION_SHEET_COUNT], *TrainingCaption;
extern ModelInstance *TrainingMarker;
extern TrainingPulse TrainingPulses[TRAINING_PULSE_COUNT];
extern char TrainingMarkerPath[], TrainingImagePath[];
extern char TrainingRikimaruImagePath[], TrainingAyameImagePath[];
extern char TrainingAudioPath[];

#endif
