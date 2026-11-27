#include "trial_editor.h"

void DrawTrialEditorHUD(void)
{
    TrialMapPlacement *placements = TrialMapPlacements;
    RECT rect = {-150, -98, 32, 32};
    CVECTOR color = {176, 176, 176, 0};
    TrialMapCell *cell = &TrialMapLayout[TrialEditorCursor[1]][TrialEditorCursor[0]];
    short count;
    int i;

    count = TrialEditorHeightBarCounts[cell->heights >> 8];
    for (i = 0; i < count; i++) {
        TrialEditorHeightSprites[1]->y = -35 - (i + 1) * 12;
        DrawSprite(TrialEditorHeightSprites[1], 4);
    }
    count = TrialEditorHeightBarCounts[cell->heights & 255];
    for (i = 0; i < count; i++) {
        TrialEditorHeightSprites[1]->y = -35 + i * 12;
        DrawSprite(TrialEditorHeightSprites[1], 4);
    }
    DrawSprite(TrialEditorHeightSprites[0], 5);

    for (i = 0; i < 20; i++, placements++) {
        if (placements->kind != 255)
            DrawTrialPlacementDot(placements,
                                  rect.x + placements->column,
                                  rect.y + placements->row);
    }
    DrawTrialEditorBorder(&rect, &color, 5);
    rect.w = rect.h = 11;
    color.r = 240;
    color.g = color.b = 64;
    /* This overview box follows the cursor even at the map edges; the scene's
     * clamped visible origin is deliberately not used here. */
    rect.x = rect.x + TrialEditorCursor[0] - 5;
    rect.y = rect.y + TrialEditorCursor[1] - 5;
    DrawTrialEditorBorder(&rect, &color, 4);

    DrawSprite(TrialEditorModeSprites[TrialEditorMode != TRIAL_EDITOR_TERRAIN], 1);
    if (TrialEditorMode != TRIAL_EDITOR_PATROLS)
        DrawSprite(TrialEditorPaletteBackground, 80);

    if (TrialEditorMode == TRIAL_EDITOR_TERRAIN) {
        TrialEditorButtonHints[0]->y = 12;
        DrawSprite(TrialEditorButtonHints[0], 80);
        TrialEditorButtonHints[1]->y = 20;
        DrawSprite(TrialEditorButtonHints[1], 80);
        TrialEditorButtonHints[3]->x = -90;
        TrialEditorButtonHints[3]->y = -80;
        DrawSprite(TrialEditorButtonHints[3], 10);
        TrialEditorButtonHints[2]->x = -10;
        TrialEditorButtonHints[2]->y = -80;
        DrawSprite(TrialEditorButtonHints[2], 10);
    } else if (TrialEditorMode == TRIAL_EDITOR_ACTORS) {
        TrialEditorButtonHints[0]->y = 12;
        DrawSprite(TrialEditorButtonHints[0], 80);
        TrialEditorButtonHints[1]->y = 20;
        DrawSprite(TrialEditorButtonHints[1], 80);
        TrialEditorButtonHints[4]->y = 28;
        DrawSprite(TrialEditorButtonHints[4], 80);
        TrialEditorButtonHints[3]->x = -90;
        TrialEditorButtonHints[3]->y = -80;
        DrawSprite(TrialEditorButtonHints[3], 10);
        TrialEditorButtonHints[2]->x = -10;
        TrialEditorButtonHints[2]->y = -80;
        DrawSprite(TrialEditorButtonHints[2], 10);
    } else {
        TrialEditorButtonHints[5]->y = 4;
        DrawSprite(TrialEditorButtonHints[5], 80);
        TrialEditorButtonHints[6]->y = 12;
        DrawSprite(TrialEditorButtonHints[6], 80);
        TrialEditorButtonHints[7]->y = 20;
        DrawSprite(TrialEditorButtonHints[7], 80);
        TrialEditorButtonHints[9]->y = 28;
        DrawSprite(TrialEditorButtonHints[9], 80);
        TrialEditorButtonHints[8]->y = 36;
        DrawSprite(TrialEditorButtonHints[8], 80);
    }
}
