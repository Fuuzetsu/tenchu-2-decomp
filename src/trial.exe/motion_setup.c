#include "motion.h"
#include "trial_actor.h"
#include "file.h"
#include "memory.h"

int abs(int value);
int sprintf(char *destination, const char *format, ...);
void *memcpy(void *target, const void *source, unsigned int bytes);

void LoadMotion(short character, short stage)
{
    char path[256];
    MotionData **cursor;
    MotionData *motion;
    short index;

    sprintf(path, MotionFileFormat, MotionDirectory, MotionFilePrefixes[character], stage);
    MotionLibrary = LoadFile(path);
    for (cursor = MotionLibrary; *cursor; cursor++)
    {
        *cursor = (MotionData *)((unsigned int)*cursor + (unsigned int)MotionLibrary);
        motion = *cursor;
        motion->position = (MotionKey *)((unsigned int)motion->position + (unsigned int)MotionLibrary);
        for (index = 0; index < motion->part_count; index++)
            motion->rotation[index] =
                (MotionKey *)((unsigned int)motion->rotation[index] + (unsigned int)MotionLibrary);
    }
    CommonMotionRegistry = SetupMotionRegist(CommonMotionRegistrations);
}

void LoadTrialMenuMotion(short mode, short stage)
{
    MotionData **cursor;
    MotionData *motion;
    short index;

    if (MotionLibrary)
        MotionLibrary = vfree(MotionLibrary);
    if (mode < 0)
        return;
    MotionLibrary = LoadFile(TrialMenuMotionPath);
    for (cursor = MotionLibrary; *cursor; cursor++)
    {
        *cursor = (MotionData *)((unsigned int)*cursor + (unsigned int)MotionLibrary);
        motion = *cursor;
        motion->position = (MotionKey *)((unsigned int)motion->position + (unsigned int)MotionLibrary);
        for (index = 0; index < motion->part_count; index++)
            motion->rotation[index] =
                (MotionKey *)((unsigned int)motion->rotation[index] + (unsigned int)MotionLibrary);
    }
}

#include "../shared/motion_manager.inc"
