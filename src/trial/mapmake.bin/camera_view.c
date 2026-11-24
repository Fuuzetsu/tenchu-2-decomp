#include "trial_editor.h"
#include "camera.h"

void UpdateTrialEditorView(void)
{
    VECTOR offset;

    offset.vx = TrialEditorEye.vx - TrialEditorTarget.vx;
    offset.vy = TrialEditorEye.vy - TrialEditorTarget.vy;
    offset.vz = TrialEditorEye.vz - TrialEditorTarget.vz;
    RotateTrialEditorVectorX(&offset, &offset, TrialEditorRotation.vx);
    RotateTrialEditorVectorY(&offset, &offset, TrialEditorRotation.vy);
    CameraReferenceView.vpx = offset.vx + TrialEditorTarget.vx;
    CameraReferenceView.vpy = offset.vy + TrialEditorTarget.vy;
    CameraReferenceView.vpz = offset.vz + TrialEditorTarget.vz;
    CameraReferenceView.vrx = TrialEditorTarget.vx;
    CameraReferenceView.vry = TrialEditorTarget.vy;
    CameraReferenceView.vrz = TrialEditorTarget.vz;
    GsSetRefView2(&CameraReferenceView);
}
