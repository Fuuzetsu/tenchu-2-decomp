#include "story.h"
#include "camera.h"

void UpdateStoryCamera(int frame)
{
    StoryMotion *motion = &StoryCameraMotion;
    StorySplineControl *control = motion->control;
    SVECTOR rotation;
    VECTOR position;
    MATRIX matrix;
    VECTOR direction;
    short result;

    if (StoryFrame < StoryScript->duration && !StoryPaused)
    {
        result = GetStoryPosition(&position, control, frame, 0);
        if (result >= 0)
        {
            CameraReferenceView.vpx = motion->position[0] += position.vx - motion->previous.vx;
            CameraReferenceView.vpy = motion->position[1] += position.vy - motion->previous.vy;
            CameraReferenceView.vpz = motion->position[2] += position.vz - motion->previous.vz;
            if (result != 0)
            {
                motion->previous.vx = motion->previous.vy = motion->previous.vz = 0;
            }
            else
            {
                motion->previous = position;
            }
        }
        control++;
        result = GetStoryRotation(&rotation, control, frame, 1);
        if (result >= 0)
        {
            RotMatrixYXZ(&rotation, &matrix);
            rotation.vx = rotation.vy = 0;
            rotation.vz = 4096;
            matrix.t[0] = matrix.t[1] = matrix.t[2] = 0;
            PushMatrix();
            SetRotMatrix(&matrix);
            SetTransMatrix(&matrix);
            RotTrans(&rotation, &direction, 0);
            PopMatrix(1);
            CameraReferenceView.vrx = CameraReferenceView.vpx + direction.vx;
            CameraReferenceView.vry = CameraReferenceView.vpy + direction.vy;
            CameraReferenceView.vrz = CameraReferenceView.vpz + direction.vz;
        }
    }
    GsSetRefView2(&CameraReferenceView);
}
