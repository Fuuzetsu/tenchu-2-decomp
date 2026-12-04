#include "story.h"

void UpdateStoryPositionSpline(StorySplineControl *control, int option)
{
    StoryMotionKey *first = control->key;
    StoryMotionKey *previous = first;
    StoryMotionKey *second = first + 1;
    StoryMotionKey *following;
    int duration, start_scale, end_scale;

    if (first->flags & STORY_FRAME_MASK)
        previous = first - 1;
    following = second;
    if ((second->flags & STORY_FRAME_MASK) < control->start_tangent.pad)
        following = first + 2;
    duration = ((second->flags & STORY_FRAME_MASK) - (first->flags & STORY_FRAME_MASK)) * 256;
    if ((second->flags & STORY_FRAME_MASK) != (previous->flags & STORY_FRAME_MASK))
        start_scale = duration / ((second->flags & STORY_FRAME_MASK) - (previous->flags & STORY_FRAME_MASK));
    else
        start_scale = 0;
    if ((following->flags & STORY_FRAME_MASK) != (first->flags & STORY_FRAME_MASK))
        end_scale = duration / ((following->flags & STORY_FRAME_MASK) - (first->flags & STORY_FRAME_MASK));
    else
        end_scale = 0;
    control->start_tangent.vx = (start_scale * (second->x + first->x)) >> 8;
    control->end_tangent.vx = (end_scale * (following->x + second->x)) >> 8;
    control->start_tangent.vy = (start_scale * (second->y + first->y)) >> 8;
    control->end_tangent.vy = (end_scale * (following->y + second->y)) >> 8;
    control->start_tangent.vz = (start_scale * (second->z + first->z)) >> 8;
    control->end_tangent.vz = (end_scale * (following->z + second->z)) >> 8;
}

void UpdateStoryRotationSpline(StorySplineControl *control, int option)
{
    StoryMotionKey *first = control->key;
    StoryMotionKey *previous = first;
    StoryMotionKey *second = first + 1;
    StoryMotionKey *following;
    int duration, start_scale, end_scale;

    if (first->flags & STORY_FRAME_MASK)
        previous = first - 1;
    following = second;
    if ((following->flags & STORY_FRAME_MASK) < control->start_tangent.pad)
        following = first + 2;
    duration = ((second->flags & STORY_FRAME_MASK) - (first->flags & STORY_FRAME_MASK)) * 256;
    if ((second->flags & STORY_FRAME_MASK) != (previous->flags & STORY_FRAME_MASK))
        start_scale = duration / ((second->flags & STORY_FRAME_MASK) - (previous->flags & STORY_FRAME_MASK));
    else
        start_scale = 0;
    if ((following->flags & STORY_FRAME_MASK) != (first->flags & STORY_FRAME_MASK))
        end_scale = duration / ((following->flags & STORY_FRAME_MASK) - (first->flags & STORY_FRAME_MASK));
    else
        end_scale = 0;
    control->start_tangent.vx = (start_scale * (second->x - previous->x)) >> 8;
    control->end_tangent.vx = (end_scale * (following->x - first->x)) >> 8;
    control->start_tangent.vy = (start_scale * (second->y - previous->y)) >> 8;
    control->end_tangent.vy = (end_scale * (following->y - first->y)) >> 8;
    control->start_tangent.vz = (start_scale * (second->z - previous->z)) >> 8;
    control->end_tangent.vz = (end_scale * (following->z - first->z)) >> 8;
}
