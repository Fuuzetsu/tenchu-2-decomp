#include "motion.h"
#include "file.h"
#include "memory.h"

int sprintf(char *destination, const char *format, ...);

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

#include "../shared/motion_manager.inc"
