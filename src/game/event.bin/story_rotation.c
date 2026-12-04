#include "story.h"
#include "motion.h"

short GetStoryRotation(SVECTOR *vector, StorySplineControl *control, short frame, int option)
{
    StoryMotionKey *key;
    short start, end, fraction, result = 0;
    int duration;

    if (control->start_tangent.pad < frame)
    {
        frame = control->start_tangent.pad;
        result = -1;
    }
    key = control->key;
    if ((key[1].flags & STORY_FRAME_MASK) < frame || frame < (key->flags & STORY_FRAME_MASK))
    {
        while (frame < (key->flags & STORY_FRAME_MASK))
            key--;
        while ((key[1].flags & STORY_FRAME_MASK) < frame)
            key++;
        control->key = key;
        UpdateStoryRotationSpline(control, option);
    }
    start = key->flags & STORY_FRAME_MASK;
    end = key[1].flags & STORY_FRAME_MASK;
    if (!((key[1].flags >> STORY_KEY_LINEAR_SHIFT) & 1) && end - start < STORY_SPLINE_FRAME_LIMIT)
    {
        if (end != start)
            fraction = ((frame - start) * SPLINE_FRACTION_SCALE) / (end - start);
        else
            fraction = 0;
        EvaluateSpline(vector, (SplineControl *)control, &SplineBasis[fraction]);
    }
    else if (end != start)
    {
        duration = end - start;
        vector->vx = key->x + (key[1].x - key->x) * (frame - start) / duration;
        vector->vy = key->y + (key[1].y - key->y) * (frame - start) / duration;
        vector->vz = key->z + (key[1].z - key->z) * (frame - start) / duration;
    }
    else
    {
        vector->vx = key->x;
        vector->vy = key->y;
        vector->vz = key->z;
    }
    if (frame == end)
        result = 1;
    return result;
}
