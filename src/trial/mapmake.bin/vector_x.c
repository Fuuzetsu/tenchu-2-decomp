#include "trial_editor.h"

void RotateTrialEditorVectorX(VECTOR *input, VECTOR *output, short angle)
{
    VECTOR rotated;
    int sine = rsin(angle);
    int cosine = rcos(angle);

    rotated.vz = (input->vz * cosine - input->vy * sine) >> 12;
    rotated.vy = (input->vz * sine + input->vy * cosine) >> 12;
    rotated.vx = input->vx;
    /* The original copies the untouched stack padding along with XYZ. */
    *output = rotated;
}
