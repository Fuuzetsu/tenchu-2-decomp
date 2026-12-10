#include "trial_editor.h"
#include "menu.h"
#include "audio.h"
#include "geometry.h"

void ControlTrialEditorCamera(short only_when_moving)
{
    if ((TrialEditorRawInput & MENU_BUTTON_L1) && TrialEditorRawPressedInput == MENU_BUTTON_CONFIRM) {
        TrialEditorTerrainView = (TrialEditorTerrainView + 1) % TRIAL_TERRAIN_VIEW_COUNT;
        PlaySoundEffect(MENU_SOUND_CURSOR_ALT, 127);
    }
    if (!TrialEditorYawStep && !TrialEditorPitchStep && !TrialEditorZoomStep) {
        /* Extra buttons reject these exact camera-control chords. */
        if (TrialEditorRawInput == (MENU_BUTTON_L1 | PAD_LEFT)) {
            TrialEditorYawStep = -64;
            TrialEditorTargetYaw = (TrialEditorRotation.vy - 1024) & 4095;
            TrialEditorViewDirection = (TrialEditorViewDirection - 1) & 3;
        } else if (TrialEditorRawInput == (MENU_BUTTON_L1 | PAD_RIGHT)) {
            TrialEditorYawStep = 64;
            TrialEditorTargetYaw = (TrialEditorRotation.vy + 1024) & 4095;
            TrialEditorViewDirection = (TrialEditorViewDirection + 1) & 3;
        } else if (TrialEditorRawInput == (MENU_BUTTON_L1 | PAD_DOWN)) {
            TrialEditorTargetPitch = ClampInt(100, 1000, TrialEditorRotation.vx - 225);
            if (TrialEditorTargetPitch != TrialEditorRotation.vx) {
                TrialEditorPitchStep = -75;
                TrialEditorTiltYawStep = 40;
            }
        } else if (TrialEditorRawInput == (MENU_BUTTON_L1 | PAD_UP)) {
            TrialEditorTargetPitch = ClampInt(100, 1000, TrialEditorRotation.vx + 225);
            if (TrialEditorTargetPitch != TrialEditorRotation.vx) {
                TrialEditorPitchStep = 75;
                TrialEditorTiltYawStep = -40;
            }
        } else if (TrialEditorRawInput == (MENU_BUTTON_L1 | MENU_BUTTON_TRIANGLE)) {
            TrialEditorTargetZoom = ClampInt(0, 7500, TrialEditorZoom + 2500);
            if (TrialEditorTargetZoom != TrialEditorZoom)
                TrialEditorZoomStep = 500;
        } else if (TrialEditorRawInput == (MENU_BUTTON_L1 | MENU_BUTTON_SQUARE)) {
            TrialEditorTargetZoom = ClampInt(0, 7500, TrialEditorZoom - 2500);
            if (TrialEditorTargetZoom != TrialEditorZoom)
                TrialEditorZoomStep = -500;
        } else if (TrialEditorRawInput == (MENU_BUTTON_L1 | MENU_BUTTON_CANCEL) &&
            TrialEditorViewDirection) {
            if (TrialEditorViewDirection != 3) {
                TrialEditorYawStep = -128;
                TrialEditorTargetYaw =
                    (TrialEditorRotation.vy - TrialEditorViewDirection * 1024) & 4095;
            } else {
                TrialEditorYawStep = 128;
                TrialEditorTargetYaw = (TrialEditorRotation.vy + 1024) & 4095;
            }
            TrialEditorViewDirection = 0;
        }
    }
    TrialEditorRotation.vy = (TrialEditorRotation.vy + TrialEditorYawStep +
                             TrialEditorTiltYawStep) & 4095;
    TrialEditorRotation.vx = (TrialEditorRotation.vx + TrialEditorPitchStep) & 4095;
    TrialEditorZoom += TrialEditorZoomStep;
    TrialEditorEye.vz += TrialEditorZoomStep;
    /* Coupled yaw alone does not trigger publication. Exact-equality stops
     * run only after publication; an off-step target is not snapped to. */
    if (!only_when_moving || TrialEditorYawStep || TrialEditorPitchStep ||
        TrialEditorZoomStep) {
        UpdateTrialEditorView();
        if (TrialEditorRotation.vy == TrialEditorTargetYaw)
            TrialEditorYawStep = 0;
        if (TrialEditorRotation.vx == TrialEditorTargetPitch) {
            TrialEditorPitchStep = 0;
            TrialEditorTiltYawStep = 0;
        }
        if (TrialEditorZoom == TrialEditorTargetZoom)
            TrialEditorZoomStep = 0;
    }
}
