#include "story.h"
#include "motion.h"

int GetStoryPosition(VECTOR *vector, StorySplineControl *control, short frame, int option)
{
    StoryMotionKey *key;
    StoryMotionKey saved;
    SVECTOR interpolated;
    short start, end, flags, fraction;
    int shift, time, duration, result = 0;

    if (control->start_tangent.pad < frame)
        return -1;
    key = control->key;
    if ((key[1].flags & STORY_FRAME_MASK) < frame || frame < (key->flags & STORY_FRAME_MASK))
    {
        while (frame < (key->flags & STORY_FRAME_MASK))
            key--;
        while ((key[1].flags & STORY_FRAME_MASK) < frame)
            key++;
        control->key = key;
        UpdateStoryPositionSpline(control, option);
    }
    start = key->flags & STORY_FRAME_MASK;
    end = key[1].flags & STORY_FRAME_MASK;
    flags = key[1].flags;
    shift = (flags >> STORY_KEY_SCALE_SHIFT) & 3;
    if (!((flags >> STORY_KEY_LINEAR_SHIFT) & 1) && end - start < STORY_SPLINE_FRAME_LIMIT)
    {
        saved = *key;
        key->x = key->y = key->z = 0;
        if (end != start)
            fraction = ((frame - start) * SPLINE_FRACTION_SCALE) / (end - start);
        else
            fraction = 0;
        EvaluateSpline(&interpolated, (SplineControl *)control, &SplineBasis[fraction]);
        *key = saved;
        vector->vx = interpolated.vx << shift;
        vector->vy = interpolated.vy << shift;
        vector->vz = interpolated.vz << shift;
    }
    else if (end != start)
    {
        time = frame - start;
        duration = end - start;
        vector->vx = (key[1].x * time << shift) / duration;
        vector->vy = (key[1].y * time << shift) / duration;
        vector->vz = (key[1].z * time << shift) / duration;
    }
    else
    {
        vector->vx = key[1].x << shift;
        vector->vy = key[1].y << shift;
        vector->vz = key[1].z << shift;
    }
    if (frame == end)
        result = 1;
    return result;
}
