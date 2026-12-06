#include "mission_training.h"

/* Grid x/y/z and target radius, caption image/lines, voice and repeat count,
 * then command and action. Radius -1 keeps the marker visible without a reach
 * test; completed records retain their narration and zero caption height. */
TrainingLesson TrainingLessons[TRAINING_LESSON_COUNT] = {
    /* Movement course. */
    {6, 3, -37, 4, 0, 0, 0, 0,
     TRAINING_REACH_NEXT_TARGET, 0},
    {-2, -2, -35, 2, 0, 1, 1, 0,
     TRAINING_LOOK_AND_LISTEN, 0},
    {-6, -2, -48, -1, 1, 1, 2, 4,
     TRAINING_PERFORM_ACTION_RANGE, ACTOR_ACTION_READY_DODGE_FORWARD},
    {-6, -2, -48, -1, 2, 1, 3, 1,
     TRAINING_PERFORM_ACTION, ACTOR_ACTION_CROUCH_IDLE},
    {-6, -2, -55, -1, 3, 1, 4, 4,
     TRAINING_PERFORM_ACTION_RANGE, ACTOR_ACTION_CROUCH_DODGE_FORWARD},
    {-6, -2, -55, -1, 4, 1, 5, 1,
     TRAINING_PERFORM_ACTION, ACTOR_ACTION_CROUCH_TURN},
    {-9, -2, -50, -1, 5, 1, 6, 3,
     TRAINING_PERFORM_ACTION_RANGE, ACTOR_ACTION_JUMP_FORWARD},
    {-18, -2, -48, -1, 6, 1, 7, 2,
     TRAINING_PERFORM_ACTION, ACTOR_ACTION_JUMP_LONG},
    {-23, -3, -48, -1, 7, 1, 8, 0,
     TRAINING_WALL_CAMERA, 0},
    {-23, -4, -51, 2, 8, 2, 9, 3,
     TRAINING_PERFORM_ACTION_RANGE, ACTOR_ACTION_LEDGE_HANG},
    {-23, -12, -41, 2, 10, 2, 10, 0,
     TRAINING_REACH_TARGET, 0},
    {0, 0, 0, 0, 0, 0, 11, 0,
     TRAINING_COMPLETE, 0},
    /* Swimming course. */
    {37, 3, -38, 4, 12, 1, 13, 0,
     TRAINING_REACH_NEXT_TARGET, 0},
    {40, 4, -53, 3, 13, 1, 14, 1,
     TRAINING_PERFORM_ACTION, ACTOR_ACTION_WATER_HIDE},
    {0, 0, 0, 0, 14, 1, 15, 4,
     TRAINING_PERFORM_ACTION, ACTOR_ACTION_UNDERWATER_STROKE},
    {0, 0, 0, 0, 15, 1, 16, 2,
     TRAINING_PERFORM_ACTION, ACTOR_ACTION_UNDERWATER_TURN},
    {0, 0, 0, 0, 16, 1, 17, 5,
     TRAINING_PERFORM_ACTION, ACTOR_ACTION_UNDERWATER_FAST_STROKE},
    {0, 0, 0, 0, 17, 1, 18, 0,
     TRAINING_LEAVE_UNDERWATER_ACTIONS, 0},
    {0, 0, 0, 0, 0, 0, 19, 0,
     TRAINING_COMPLETE, 0},
    /* Shuriken course. */
    {-39, -4, -11, 4, 18, 1, 20, 0,
     TRAINING_SELECT_SHURIKEN, 0},
    {0, 0, 0, 0, 19, 2, 21, 3,
     TRAINING_THROW_SHURIKEN, 0},
    {0, 0, 0, 0, 0, 0, 22, 0,
     TRAINING_COMPLETE, 0},
    /* Combat course. */
    {45, 3, -20, 4, 0, 0, 23, 0,
     TRAINING_REACH_NEXT_TARGET, 0},
    {66, 2, -23, 3, 21, 1, 24, 2,
     TRAINING_PERFORM_ACTION_RANGE, ACTOR_ACTION_ATTACK_START},
    {0, 0, 0, 0, 22, 1, 25, 1,
     TRAINING_PERFORM_ACTION, ACTOR_ACTION_SHEATHE_WEAPON},
    {0, 0, 0, 0, 23, 2, 26, 0,
     TRAINING_DEFEAT_GUARDS, 0},
    {0, 0, 0, 0, 0, 0, 27, 0,
     TRAINING_COMPLETE, 0},
};

short TrainingCourseStarts[TRAINING_COURSE_COUNT] = {0, 12, 19, 22};
short TrainingVoice = -1;
short TrainingCourse = -1;

TrainingBounds TrainingCourseBounds[TRAINING_COURSE_COUNT] = {
    {-34, 9, -61, -32},
    {30, 52, -59, -38},
    {-49, -33, -17, -3},
    {41, 72, -31, 9},
};

TrainingLesson *CurrentTrainingLesson = 0;
TrainingLesson *TrainingTarget = 0;
short TrainingRepetitions = 0;
short TrainingPreviousCamera = 0;
