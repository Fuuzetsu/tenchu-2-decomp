#include "motion.h"

short PlayMotion(MotionManager *manager, short skip_pose)
{
    if (manager->loop < 0)
        return -1;
    if (!skip_pose)
    {
        if (manager->count < 0)
            SweepMotion(manager);
        else
            ActiveMotion(manager);
    }
    /* Even skip_pose advances time. HoldMotion can set a negative loop value
     * above; this increment still runs and turns its zero-time pose -2 to -1. */
    if (++manager->count > manager->motion->time)
    {
        manager->count = 0;
        manager->loop++;
    }
    return manager->count;
}

void SweepMotion(MotionManager *manager)
{
    ModelInstance *model = manager->model;
    ModelPart *part = model->parts;
    SplineControl *control = manager->control;
    short count = -manager->count;
    short index;

    if (manager->mask & MOTION_MASK_ROOT)
    {
        part->coord.coord.t[0] +=
            (control->key->x - part->coord.coord.t[0]) / count;
        part->coord.coord.t[2] +=
            (control->key->z - part->coord.coord.t[2]) / count;
        part->coord.coord.t[1] +=
            (((control->key->y * manager->model->root.rotation.pad) >> 12) -
             part->coord.coord.t[1]) / count;
    }
    for (index = 0, control++; index < manager->part_count; index++, control++, part++)
    {
        if (manager->mask & (1 << index))
        {
            part->rotation.vx += (control->key->x - part->rotation.vx) / count;
            part->rotation.vy += (control->key->y - part->rotation.vy) / count;
            part->rotation.vz += (control->key->z - part->rotation.vz) / count;
            UpdateModelPart(part);
        }
    }
}

void HoldMotion(MotionManager *manager)
{
    SplineControl *control = manager->control;
    ModelInstance *model = manager->model;
    ModelPart *part = model->parts;
    short index;

    if (manager->mask & MOTION_MASK_ROOT)
    {
        part->coord.coord.t[0] = control->key->x;
        part->coord.coord.t[2] = control->key->z;
        part->coord.coord.t[1] =
            (control->key->y * manager->model->root.rotation.pad) >> 12;
    }
    for (index = 0, control++; index < manager->part_count; index++, control++, part++)
    {
        if (manager->mask & (1 << index))
        {
            part->rotation.vx = control->key->x;
            part->rotation.vy = control->key->y;
            part->rotation.vz = control->key->z;
            UpdateModelPart(part);
        }
    }
    manager->loop = MOTION_LOOP_STATIC_POSE;
}

void ActiveMotion(MotionManager *manager)
{
    SplineControl *control = manager->control;
    ModelInstance *model = manager->model;
    ModelPart *part = model->parts;
    SVECTOR vector;
    short index;

    if (manager->motion->time == 0)
    {
        HoldMotion(manager);
        return;
    }
    if (manager->mask & MOTION_MASK_ROOT)
    {
        GetSpline(&vector, control, manager->count);
        part->coord.coord.t[0] = vector.vx;
        part->coord.coord.t[2] = vector.vz;
        part->coord.coord.t[1] = (vector.vy * manager->model->root.rotation.pad) >> 12;
    }
    /* Preserve the signed test of MOTION_MASK_ROOT_XZ. */
    if ((int)manager->mask >= 0)
    {
        part->coord.coord.t[0] = 0;
        part->coord.coord.t[2] = 0;
    }
    for (index = 0, control++; index < manager->part_count; index++, control++, part++)
    {
        if (manager->mask & (1 << index))
        {
            GetSpline(&part->rotation, control, manager->count);
            UpdateModelPart(part);
        }
    }
}

void UpdateSplineControl(SplineControl *control)
{
    MotionKey *key = control->key;
    MotionKey *next = key + 1;
    MotionKey *previous = key;
    MotionKey *following;
    int interval;
    int start_slope, end_slope;

    if (key->time != 0)
        previous--;
    following = next;
    if (next->time < control->start_tangent.pad)
        following++;
    {
        /* Intervals wrap through a signed byte before the fixed-point shift. */
        short difference = next->time - key->time;
        interval = (signed char)difference << 8;
    }
    start_slope = (short)(interval / (next->time - previous->time));
    end_slope = (short)(interval / (following->time - key->time));
    control->start_tangent.vx = (start_slope * (next->x - previous->x)) >> 8;
    control->end_tangent.vx = (end_slope * (following->x - key->x)) >> 8;
    control->start_tangent.vy = (start_slope * (next->y - previous->y)) >> 8;
    control->end_tangent.vy = (end_slope * (following->y - key->y)) >> 8;
    control->start_tangent.vz = (start_slope * (next->z - previous->z)) >> 8;
    control->end_tangent.vz = (end_slope * (following->z - key->z)) >> 8;
}

void GetSpline(SVECTOR *vector, SplineControl *control, short count)
{
    MotionKey *key;
    short fraction;

    if (count > control->start_tangent.pad)
        return;
    key = control->key;
    if (key[1].time < count || count < key->time)
    {
        while (count < key->time)
            key--;
        while (count > key[1].time)
            key++;
        control->key = key;
        UpdateSplineControl(control);
    }
    fraction = ((count - key->time) * SPLINE_FRACTION_SCALE) / (key[1].time - key->time);
    EvaluateSpline(vector, control, &SplineBasis[fraction]);
}
