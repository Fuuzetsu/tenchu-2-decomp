#include "trial_editor.h"
#include "memory.h"
#include "menu.h"

void FreeTrialEditor(short result)
{
    int i;

    vfree(TrialEditorFogImageData);
    FreeSprite(TrialEditorHeightSprites[0]);
    FreeSprite(TrialEditorHeightSprites[1]);
    FreeSprite(TrialEditorModeSprites[0]);
    FreeSprite(TrialEditorModeSprites[1]);
    FreeSprite(TrialEditorPaletteBackground);
    FreeSprite(TrialEditorPaletteCursor);
    FreeSprite(TrialEditorCommandHighlight);
    for (i = 0; i < TRIAL_EDITOR_THUMBNAIL_COUNT; i++) {
        if (TrialEditorActorThumbnails[i]) {
            FreeSprite(TrialEditorActorThumbnails[i]);
            TrialEditorActorThumbnails[i] = 0;
        }
    }
    for (i = 0; i < 7; i++)
        FreeSprite(TrialEditorCommandLabels[i]);
    for (i = 0; i < 11; i++)
        FreeSprite(TrialEditorHeightIcons[i]);
    for (i = 0; i < 10; i++)
        FreeSprite(TrialEditorButtonHints[i]);
    FreeSprite(TrialEditorHeightBackdrop);
    FreeBackground(TrialEditorHelpBackground);
    FreeModelInstance(TrialEditorPatrolMarkerModel);
    TrialEditorPatrolMarkerModel = 0;
    for (i = 0; i < 7; i++) {
        FreeModelInstance(TrialEditorRouteModels[i]);
        TrialEditorRouteModels[i] = 0;
    }
    FreePointerBundle(TrialEditorRouteModelArchive);
    for (i = 0; i < TRIAL_EDITOR_PLACEMENT_MODEL_COUNT; i++) {
        FreeModelInstance(TrialEditorPlacementModels[i]);
        TrialEditorPlacementModels[i] = 0;
    }
    FreePointerBundle(TrialEditorPlacementModelArchive);
    vfree(TrialEditorTerrainLabels);
    SelectMenuFont(-1);
    /* A playtest keeps the loaded theme for the resident trial engine. */
    if (result == -1)
        FreeTrialMapTheme();
}
