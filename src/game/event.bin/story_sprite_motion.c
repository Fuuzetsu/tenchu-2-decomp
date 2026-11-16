#include "story.h"

void UpdateStorySpriteMotion(StoryMotion *motion, int frame)
{
    StorySplineControl *control = motion->control;
    SVECTOR rotation;
    VECTOR position;
    short result;

    result = GetStoryPosition(&position, control, frame, 1);
    if (result >= 0)
    {
        motion->position[0] += position.vx - motion->previous.vx;
        motion->position[1] += position.vy - motion->previous.vy;
        motion->position[2] += position.vz - motion->previous.vz;
        if (result == 0)
        {
            motion->previous = position;
        }
        else
        {
            motion->previous.vx = motion->previous.vy = motion->previous.vz = 0;
        }
    }
    else
    {
        motion->previous.vx = motion->previous.vy = motion->previous.vz = 0;
    }
    control++;
    GetStoryRotation(&rotation, control, frame, 1);
    motion->visual.sprite->r = (rotation.vy + 0x800U) >> 4;
    motion->visual.sprite->g = (rotation.vy + 0x800U) >> 4;
    motion->visual.sprite->b = (rotation.vy + 0x800U) >> 4;
}
