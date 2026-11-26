#include "motion.h"
#include "file.h"
#include "memory.h"
#include "menu.h"

void LoadMenuMotion(short mode, short unused)
{
    MotionData **cursor;
    MotionData *motion;
    short index;

    if (MotionLibrary)
        MotionLibrary = vfree(MotionLibrary);
    if (mode >= 0) {
        MotionLibrary = LoadFile(MenuMotionPath);
        for (cursor = MotionLibrary; *cursor; cursor++) {
            *cursor = (MotionData *)((unsigned int)*cursor + (unsigned int)MotionLibrary);
            motion = *cursor;
            motion->position =
                (MotionKey *)((unsigned int)motion->position + (unsigned int)MotionLibrary);
            for (index = 0; index < motion->part_count; index++)
                motion->rotation[index] =
                    (MotionKey *)((unsigned int)motion->rotation[index] + (unsigned int)MotionLibrary);
        }
    }
}

#include "../shared/motion_manager.inc"
