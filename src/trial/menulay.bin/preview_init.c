#include "trial_menu_overlay.h"
#include "trial_actor.h"
#include "camera.h"
#include "model_draw.h"
#include "file.h"
#include "memory.h"
#include "save_state.h"
#include "trial_mission.h"

int sprintf(char *destination, const char *format, ...);
void *memcpy(void *destination, const void *source, unsigned int size);

/* Load all three character previews and rebuild the available preset list. */
void InitTrialMenuPreviews(void)
{
    char path[64];
    char *names[3] = {"rikimaru", "ayame", "tatumaru"};
    /* Village through western castle: either character/mission pair unlocks
     * that theme's preset. Dojo is initially open; office uses its unlock code. */
    unsigned char prerequisites[TRIAL_MAP_OFFICE - TRIAL_MAP_VILLAGE][4] = {
        {0, 1, 1, 1}, {0, 2, 1, 2}, {0, 3, 1, 3}, {0, 6, 0, 6},
        {0, 5, 1, 4}, {1, 6, 1, 6}, {0, 8, 1, 8}, {0, 9, 1, 9},
        {0, 10, 1, 10}, {2, 6, 2, 6}
    };
    MotionKey *position;
    VECTOR *look_at;
    int i, count;
    unsigned char *unlocked;

    ModelDrawMode = MODEL_DRAW_FADED;
    LoadTrialMenuMotion(0, 0);
    SetupMotionRegist(TrialMenuPreviewRegistry);
    for (i = 0; i < 3; i++) {
        sprintf(path, "%s%s.arc", "o:\\cdimage\\game\\actor\\", names[i]);
        LoadTimBundle(LoadFile(path));
        sprintf(path, "%s%s.mdl", "o:\\cdimage\\game\\actor\\", names[i]);
        TrialMenuPreviewModelData[i] = LoadFile(path);
        TrialMenuPreviewModels[i] = CreateModelInstance(TrialMenuPreviewModelData[i]);
        SetupMotionManager(&TrialMenuPreviewMotions[i], TrialMenuPreviewRegistry,
                           TrialMenuPreviewModels[i]);
        TrialMenuPreviewModels[i]->root.coord.coord.t[0] = 1500;
        TrialMenuPreviewModels[i]->root.coord.coord.t[1] = 800;
    }
    /* View Y is retained; the original clears view Z before setting it again. */
    look_at = (VECTOR *)&CameraReferenceView.vrx;
    CameraReferenceView.vpx = CameraReferenceView.vpz =
        look_at->vx = look_at->vy = look_at->vz = 0;
    CameraReferenceView.vpz = -5000;
    CameraReferenceView.rz = 0;
    GsSetRefView2(&CameraReferenceView);
    ShowMissionLoading(7);
    for (i = 0; i < 3; i++) {
        UpdateMotion(&TrialMenuPreviewMotions[i], i);
        TrialMenuPreviewMotions[i].motion->blend = 5;
        position = TrialMenuPreviewMotions[i].motion->position;
        for (;;) {
            position->x = 0;
            position->z = -500;
            if (position->time == TrialMenuPreviewMotions[i].motion->time)
                break;
            position++;
        }
    }
    /* All three managers start on action zero after adjusting the three motions. */
    UpdateMotion(&TrialMenuPreviewMotions[0], 0);
    UpdateMotion(&TrialMenuPreviewMotions[1], 0);
    UpdateMotion(&TrialMenuPreviewMotions[2], 0);
    ShowMissionLoading(8);
    TrialMenuPresetSettings = LoadFile("o:\\cdimage\\trial\\mission\\default.mhd");
    for (i = 0; i < TRIAL_PRESET_COUNT; i++)
        memcpy(TrialMenuPresetSettings[i].records, TrialMenuPresetRecords[i],
               sizeof(TrialMenuPresetSettings[i].records));
    for (i = 0; i < TRIAL_PRESET_COUNT; i++) {
        if (SaveState->trial_preset_unlocked[i])
            TrialMenuPresetUnlocked[i] = 1;
        else
            TrialMenuPresetUnlocked[i] = 0;
    }
    /* The first five presets are always available, written from 4 down to 0. */
    {
        int default_unlocked = 1;
        for (i = TRIAL_PRESET_MAP_UNLOCK_BASE + TRIAL_MAP_DOJO,
             unlocked = &TrialMenuPresetUnlocked[i]; i >= 0; i--, unlocked--)
            *unlocked = default_unlocked;
    }
    for (i = 0; i < TRIAL_MAP_OFFICE - TRIAL_MAP_VILLAGE; i++) {
        if ((unsigned int)(SaveState->records[prerequisites[i][0]][prerequisites[i][1]].time_tenths - 1) <=
                MISSION_RECORD_UNCLEARED - 2 ||
            (unsigned int)(SaveState->records[prerequisites[i][2]][prerequisites[i][3]].time_tenths - 1) <=
                MISSION_RECORD_UNCLEARED - 2)
            TrialMenuPresetUnlocked[i + (TRIAL_PRESET_MAP_UNLOCK_BASE + TRIAL_MAP_VILLAGE)] = 1;
    }
    for (i = 0, count = 0; i < TRIAL_PRESET_COUNT; i++)
        if (TrialMenuPresetUnlocked[i])
            count++;
    TrialMenuMissionLists[TRIAL_LIST_PRESETS] = valloc(TRIAL_PRESET_COUNT * sizeof(TrialMenuMissionSettings));
    TrialMenuMissionCounts[TRIAL_LIST_PRESETS] = count;
    for (i = 0, count = 0; i < TRIAL_PRESET_COUNT; i++) {
        if (TrialMenuPresetUnlocked[i]) {
            TrialMenuMissionLists[TRIAL_LIST_PRESETS][count] = TrialMenuPresetSettings[i];
            TrialMenuPresetMissionIndices[count] = i;
            count++;
        }
    }
    TrialMenuPresetEditingEnabled = SaveState->trial_preset_editing_enabled;
}
