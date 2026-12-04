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

MotionRegistry *SetupMotionRegist(MotionRegistry *registry)
{
    short index, motion_index;

    for (index = 0; registry[index].action >= 0; index++)
    {
        for (motion_index = 0; MotionLibrary[motion_index]; motion_index++)
            if (MotionLibrary[motion_index]->id == registry[index].id)
                break;
        registry[index].motion =
            MotionLibrary[motion_index]->id == registry[index].id
            ? MotionLibrary[motion_index] : 0;
    }
    return registry;
}

void SetupMotionManager(MotionManager *manager, MotionRegistry *registry, ModelInstance *model)
{
    short index;

    manager->mask = MOTION_MASK_ALL;
    if (registry)
        manager->registry = SetupMotionRegist(registry);
    else
    {
        for (index = 0; manager->registry[index].action >= 0; index++)
            ;
        if (manager->registry[index].motion)
            manager->registry[index].motion = vfree(manager->registry);
    }
    if (model == 0)
        vfree(manager->control);
    else
    {
        manager->model = model;
        manager->control = valloc((model->header->part_count + 1) * sizeof(SplineControl));
    }
}

/* RESTART keeps the current data pointer but still publishes action -1. */
short UpdateMotion(MotionManager *manager, short action)
{
    MotionRegistry *registry = manager->registry;
    SplineControl *control = manager->control;
    MotionData *motion;
    short index, axis;
    short *rotation;
    int value;

    if (action != MOTION_ACTION_RESTART)
    {
        for (index = 0; registry[index].action >= 0; index++)
            if (registry[index].action == action)
                break;
        if (registry[index].action < 0)
        {
            registry = CommonMotionRegistry;
            if (registry == 0)
                return -1;
            for (index = 0; registry[index].action >= 0; index++)
                if (registry[index].action == action)
                    break;
            if (registry[index].action < 0)
                return -1;
        }
        manager->motion = registry[index].motion;
    }
    motion = manager->motion;
    manager->action = action;
    manager->count = -motion->blend;
    manager->loop = 0;
    manager->part_count = motion->part_count;
    index = manager->model->header->part_count;
    if (index < manager->part_count)
        manager->part_count = index;
    for (index = 0; index <= manager->part_count; control++, index++)
    {
        if (index)
            control->key = motion->rotation[index - 1];
        else
            control->key = motion->position;
        control->start_tangent.pad = motion->time;
        if (manager->motion->time)
            UpdateSplineControl(control);
        if (index == 0)
            continue;
        for (axis = 0, rotation = &manager->model->parts[index - 1].rotation.vx;
             axis < 3; axis++, rotation++)
        {
            value = *rotation;
            if (abs(value) > 2048)
                *rotation = value < 0 ? value + 4096 : value - 4096;
            *rotation %= 4096;
        }
    }
    manager->mask |= MOTION_MASK_ROOT_XZ;
    return motion->id;
}

short OverlayMotion(MotionManager *manager, short action, unsigned int mask)
{
    MotionManager saved_manager = *manager;
    SplineControl saved_controls[21];
    short result, index;

    memcpy(saved_controls, manager->control,
           (manager->model->header->part_count + 1) * sizeof(SplineControl));
    result = UpdateMotion(manager, action);
    manager->motion = saved_manager.motion;
    manager->action = saved_manager.action;
    manager->count = saved_manager.count;
    manager->loop = saved_manager.loop;
    if (!(mask & MOTION_MASK_ROOT))
        manager->control[0] = saved_controls[0];
    for (index = 0; index < manager->part_count - 1; index++)
        if (!(mask & (1 << index)))
            manager->control[index + 1] = saved_controls[index + 1];
    return result;
}
