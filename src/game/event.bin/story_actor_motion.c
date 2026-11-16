#include "story.h"

void UpdateStoryActorMotion(StoryMotion *motion, int frame)
{
    ModelPart *part = motion->visual.model->parts;
    StorySplineControl *control = motion->control;
    VECTOR position;
    int index;

    index = (short)GetStoryPosition(&position, control, frame, 1);
    if (index >= 0)
    {
        part->coord.coord.t[0] = motion->position[0] += position.vx - motion->previous.vx;
        part->coord.coord.t[1] = motion->position[1] += position.vy - motion->previous.vy;
        part->coord.coord.t[2] = motion->position[2] += position.vz - motion->previous.vz;
        if (index == 0)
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
        part->coord.coord.t[0] = motion->position[0];
        part->coord.coord.t[1] = motion->position[1];
        part->coord.coord.t[2] = motion->position[2];
        motion->previous.vx = motion->previous.vy = motion->previous.vz = 0;
    }
    control++;
    for (index = 0; index < motion->animation->part_count; index++, control++, part++)
    {
        GetStoryRotation(&part->rotation, control, frame, 1);
        UpdateModelPart(part);
    }
}

void HoldStoryActorMotion(StoryMotion *motion, int frame)
{
    ModelPart *part = motion->visual.model->parts;
    StorySplineControl *control;
    int index;

    part->coord.coord.t[0] = motion->position[0];
    part->coord.coord.t[1] = motion->position[1];
    part->coord.coord.t[2] = motion->position[2];
    control = motion->control + 1;
    for (index = 0; index < motion->animation->part_count; index++, control++, part++)
    {
        GetStoryRotation(&part->rotation, control, frame, 1);
        UpdateModelPart(part);
    }
}
