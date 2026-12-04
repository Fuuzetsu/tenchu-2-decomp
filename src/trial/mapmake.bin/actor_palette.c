#include "trial_editor.h"
#include "menu.h"

void DrawTrialEditorActorPalette(void)
{
    TrialMapCell *cell = &TrialMapLayout[TrialEditorCursor[1]][TrialEditorCursor[0]];
    GsSPRITE *sprite;
    unsigned char kind;
    int first, i, index, placement, thumbnail;

    if (TrialEditorMode != TRIAL_EDITOR_PATROLS) {
        first = TrialEditorActorChoiceIndex - TrialEditorActorChoiceColumn;
        if (first < 0)
            first += TrialEditorActorChoiceCount;
        for (i = 0; i < TRIAL_EDITOR_PALETTE_COLUMNS; i++) {
            index = (first + i) % TrialEditorActorChoiceCount;
            thumbnail = TrialEditorActorChoices[index].thumbnail;
            TrialEditorActorThumbnails[thumbnail]->x = -63 + i * 40;
            TrialEditorActorThumbnails[thumbnail]->y = 83;
            TrialEditorActorThumbnails[thumbnail]->scalex =
                TrialEditorActorThumbnails[thumbnail]->scaley =
                TrialEditorActorChoiceIndex == index ? 3072 : 2048;
            DrawSprite(TrialEditorActorThumbnails[thumbnail], 5);
        }
        TrialEditorPaletteCursor->x = TrialEditorActorChoiceColumn * 40 - 63;
        DrawSprite(TrialEditorPaletteCursor, 78);
        kind = TrialEditorActorChoices[TrialEditorActorChoiceIndex].kind;
        for (i = 0; TrialEditorActorDescriptions[i].kind != kind; i++)
            ;
        DrawMenuText(TrialEditorActorDescriptions[i].name, -80, 106);
    }

    if (TrialEditorMode == TRIAL_EDITOR_PATROLS)
        placement = TrialEditorPatrolPlacement;
    else {
        placement = cell->placement;
        if (placement == TRIAL_MAP_NO_PLACEMENT)
            return;
    }
    kind = TrialEditorMissionData.placements[(short)placement].kind;
    thumbnail = FindTrialEditorActorKind(kind);
    sprite = TrialEditorActorThumbnails[thumbnail];
    sprite->scalex = sprite->scaley = 4096;
    sprite->x = -130;
    sprite->y = 100;
    DrawSprite(sprite, 5);
}
