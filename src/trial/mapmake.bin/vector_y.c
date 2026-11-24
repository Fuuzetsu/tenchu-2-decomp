#include "trial_editor.h"

void RotateTrialEditorVectorY(VECTOR *input, VECTOR *output, short angle)
{
    VECTOR rotated;
    int sine = rsin(angle);
    int cosine = rcos(angle);

    rotated.vx = (input->vx * cosine - input->vz * sine) >> 12;
    rotated.vz = (input->vx * sine + input->vz * cosine) >> 12;
    rotated.vy = input->vy;
    /* The original copies the untouched stack padding along with XYZ. */
    *output = rotated;
}
