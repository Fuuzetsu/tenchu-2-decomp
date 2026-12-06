#include "trial_editor.h"
#include "camera.h"
#include "gpu_packets.h"
#include "hud.h"
#include "memory.h"
#include "menu.h"

int sprintf(char *destination, const char *format, ...);

void InitTrialEditor(short map)
{
    PointerBundle *bundle;
    GsIMAGE *image;
    GsSPRITE *background, *cursor, *highlight;
    void *data;
    int i, size;

    TrialEditorTerrainChanged = 0;
    TrialEditorRepeatTicks = 0;
    TrialEditorTerrainView = TRIAL_TERRAIN_VIEW_NORMAL;
    TrialEditorCellEdited = 0;
    TrialEditorMode = TRIAL_EDITOR_TERRAIN;
    TrialEditorPatrolPreviewStep = 0;
    TrialEditorPatrolPreviewDirection = 0;
    TrialEditorSkipCursor = 0;
    TrialEditorActorChoiceIndex = 0;
    TrialEditorCommandSelection = 0;
    TrialEditorTerrainColumn = 0;
    TrialEditorActorChoiceColumn = 0;
    TrialEditorResetTicks = 0;
    for (i = TRIAL_EDITOR_THUMBNAIL_COUNT - 1; i >= 0; i--)
        TrialEditorActorThumbnails[i] = 0;

    if (!TrialEditorResume) {
        TrialEditorCursor[0] = TrialEditorCursor[1] = 0;
        TrialEditorVisibleOrigin[0] = TrialEditorVisibleOrigin[1] = 0;
        TrialEditorViewDirection = 0;
        setVector(&TrialEditorEye, -15500, 0, -500);
        setVector(&TrialEditorTarget, -15500, 0, 15500);
        setVector(&TrialEditorAuxiliaryVector0, 0, 0, 0);
        setVector(&TrialEditorAuxiliaryVector1, 0, 0, 0);
        setVector(&TrialEditorRotation, 1000, 0, 0);
        setVector(&TrialEditorAuxiliaryRotation, 1000, 0, 0);
        TrialEditorZoom = 0;
        TrialEditorTargetYaw = 0;
        TrialEditorTargetPitch = 0;
        TrialEditorTargetZoom = 0;
        TrialEditorYawStep = 0;
        TrialEditorPitchStep = 0;
        TrialEditorZoomStep = 0;
        TrialEditorTiltYawStep = 0;
    }
    BuildTrialEditorActorChoices();
    SelectMenuFont(0);
    sprintf(TrialEditorResourcePath, "%sstage%02d\\stage%02d.txt",
            "o:\\cdimage\\TRIAL\\STAGE\\", map + 1, map + 1);
    TrialEditorTerrainLabels = LoadFile(TrialEditorResourcePath);
    size = vsize(TrialEditorTerrainLabels);
    /* Entries end in period, CR, LF. Keep the original size-wide scan and
     * one-byte lookahead; consumers skip all three delimiter bytes. */
    for (i = 0; i < size; i++) {
        if (TrialEditorTerrainLabels[i] == '.' &&
            TrialEditorTerrainLabels[i + 1] == '\r')
            TrialEditorTerrainLabels[i] = 0;
    }

    sprintf(TrialEditorResourcePath, "%sstage%02d\\chara%02d.arc",
            "o:\\cdimage\\TRIAL\\STAGE\\", map + 1, map + 1);
    data = LoadFile(TrialEditorResourcePath);
    bundle = RelocatePointerBundle(data);
    for (i = 0; i < (bundle->count & 0x7fffffff); i++) {
        image = LoadTimImage((void *)bundle->entries[i]);
        TrialEditorActorThumbnails[i] = CreateSprite(image);
        TrialEditorActorThumbnails[i]->my = TrialEditorActorThumbnails[i]->h;
    }
    FreePointerBundle(bundle);
    LoadTrialMapTheme(map, TrialEditorResume);

    sprintf(TrialEditorResourcePath, "%smapedit.arc", "o:\\cdimage\\trial\\mapedit\\");
    data = LoadFile(TrialEditorResourcePath);
    bundle = RelocatePointerBundle(data);
    image = LoadTimImage((void *)bundle->entries[3]);
    TrialEditorHeightSprites[0] = CreateSprite(image);
    TrialEditorHeightSprites[0]->x = 135;
    TrialEditorHeightSprites[0]->y = -40;
    image = LoadTimImage((void *)bundle->entries[0]);
    TrialEditorHeightSprites[1] = CreateSprite(image);
    TrialEditorHeightSprites[1]->x = 135;
    TrialEditorHeightSprites[1]->attribute |= 0x40000000;

    image = LoadTimImage((void *)bundle->entries[6]);
    TrialEditorModeSprites[0] = CreateSprite(image);
    TrialEditorModeSprites[0]->h /= 2;
    TrialEditorModeSprites[0]->my = TrialEditorModeSprites[0]->h / 2;
    TrialEditorModeSprites[0]->x = 0;
    TrialEditorModeSprites[0]->y = -95;
    TrialEditorModeSprites[1] = CreateSprite(image);
    TrialEditorModeSprites[1]->h /= 2;
    TrialEditorModeSprites[1]->my = TrialEditorModeSprites[1]->h / 2;
    TrialEditorModeSprites[1]->v += TrialEditorModeSprites[1]->h;
    TrialEditorModeSprites[1]->x = 0;
    TrialEditorModeSprites[1]->y = -95;

    image = LoadTimImage((void *)bundle->entries[5]);
    background = CreateSprite(image);
    background->x = 20;
    background->y = 80;
    TrialEditorPaletteBackground = background;
    image = LoadTimImage((void *)bundle->entries[2]);
    cursor = CreateSprite(image);
    cursor->y = 80;
    TrialEditorPaletteCursor = cursor;
    image = LoadTimImage((void *)bundle->entries[1]);
    highlight = CreateSprite(image);
    highlight->x = -80;
    highlight->y = -20;
    TrialEditorCommandHighlight = highlight;

    image = LoadTimImage((void *)bundle->entries[4]);
    for (i = 0; i < 7; i++) {
        TrialEditorCommandLabels[i] = CreateSprite(image);
        TrialEditorCommandLabels[i]->h /= 7u;
        TrialEditorCommandLabels[i]->my = TrialEditorCommandLabels[i]->h / 2;
        TrialEditorCommandLabels[i]->v += TrialEditorCommandLabels[i]->h * i;
        TrialEditorCommandLabels[i]->x = -80;
        TrialEditorCommandLabels[i]->r = TrialEditorCommandLabels[i]->g =
            TrialEditorCommandLabels[i]->b = 64;
    }
    TrialEditorCommandLabels[0]->y = -50;
    TrialEditorCommandLabels[1]->y = -50;
    TrialEditorCommandLabels[2]->y = -38;
    TrialEditorCommandLabels[3]->y = -26;
    TrialEditorCommandLabels[4]->y = -14;
    TrialEditorCommandLabels[5]->y = -2;
    TrialEditorCommandLabels[6]->y = 10;
    TrialEditorCommandLabels[0]->r = TrialEditorCommandLabels[0]->g =
        TrialEditorCommandLabels[0]->b = 128;
    TrialEditorCommandLabels[1]->r = TrialEditorCommandLabels[1]->g =
        TrialEditorCommandLabels[1]->b = 128;
    LoadTimImage((void *)bundle->entries[7]);
    for (i = 0; i < 7; i++)
        LoadTimImage((void *)bundle->entries[i + 8]);

    image = LoadTimImage((void *)bundle->entries[17]);
    for (i = 0; i < 11; i++) {
        TrialEditorHeightIcons[i] = CreateSprite(image);
        TrialEditorHeightIcons[i]->h /= 11u;
        TrialEditorHeightIcons[i]->mx = 0;
        TrialEditorHeightIcons[i]->my = TrialEditorHeightIcons[i]->h / 2;
        TrialEditorHeightIcons[i]->v += TrialEditorHeightIcons[i]->h * i;
        TrialEditorHeightIcons[i]->x = -152;
    }
    image = LoadTimImage((void *)bundle->entries[16]);
    TrialEditorHeightBackdrop = CreateSprite(image);
    TrialEditorHeightBackdrop->mx = 0;
    TrialEditorHeightBackdrop->x = -152;
    TrialEditorHeightBackdrop->r = 110;
    TrialEditorHeightBackdrop->g = 108;
    TrialEditorHeightBackdrop->b = 77;
    InitEffectSprite(&HudDigit, LoadTimImage((void *)bundle->entries[18]), 0);
    HudDigit.w = 4;
    HudDigit.h = 5;
    HudDigit.mx = 2;
    HudDigit.my = 3;

    image = LoadTimImage((void *)bundle->entries[19]);
    for (i = 0; i < 10; i++) {
        TrialEditorButtonHints[i] = CreateSprite(image);
        TrialEditorButtonHints[i]->h /= 10u;
        TrialEditorButtonHints[i]->mx = 0;
        TrialEditorButtonHints[i]->my = TrialEditorButtonHints[i]->h / 2;
        TrialEditorButtonHints[i]->v += TrialEditorButtonHints[i]->h * i;
        TrialEditorButtonHints[i]->x = -156;
    }
    FreePointerBundle(bundle);

    sprintf(TrialEditorResourcePath, "%slayimg.arc", "o:\\cdimage\\trial\\mapedit\\");
    data = LoadFile(TrialEditorResourcePath);
    bundle = RelocatePointerBundle(data);
    for (i = 0; i < (bundle->count & 0x7fffffff); i++)
        LoadTimImage((void *)bundle->entries[i]);
    FreePointerBundle(bundle);
    sprintf(TrialEditorResourcePath, "%senemymdl.arc", "o:\\cdimage\\trial\\mapedit\\");
    TrialEditorPlacementModelArchive = RelocatePointerBundle(LoadFile(TrialEditorResourcePath));
    for (i = 0; i < (TrialEditorPlacementModelArchive->count & 0x7fffffff); i++)
        TrialEditorPlacementModels[i] =
            CreateModelInstance((void *)TrialEditorPlacementModelArchive->entries[i]);
    sprintf(TrialEditorResourcePath, "%stracemdl.arc", "o:\\cdimage\\trial\\mapedit\\");
    TrialEditorRouteModelArchive = RelocatePointerBundle(LoadFile(TrialEditorResourcePath));
    TrialEditorPatrolMarkerModel = CreateModelInstance((void *)TrialEditorRouteModelArchive->entries[0]);
    for (i = 0; i < 7; i++)
        TrialEditorRouteModels[i] = CreateModelInstance((void *)TrialEditorRouteModelArchive->entries[i + 1]);

    sprintf(TrialEditorResourcePath, "%shelp.tim", "o:\\cdimage\\trial\\mapedit\\");
    data = LoadFile(TrialEditorResourcePath);
    TrialEditorHelpBackground = CreateBackground(LoadTimImage(data));
    vfree(data);
    sprintf(TrialEditorResourcePath, "%sfogdat.tim", "o:\\cdimage\\trial\\mapedit\\");
    TrialEditorFogImageData = LoadFile(TrialEditorResourcePath);

    TrialEditorTerrainBrush = TrialMapLayout[0][0];
    TrialEditorTerrainPreview.terrain_group = 255;
    TrialEditorTerrainPreview.unknown9 = 0;
    TrialEditorTerrainGroupIndex = TrialEditorTerrainBrush.terrain_group;
    CameraReferenceView.rz = 0;
    CameraReferenceView.super = 0;
    CameraReferenceView.vrx = TrialEditorTarget.vx;
    CameraReferenceView.vry = TrialEditorTarget.vy;
    CameraReferenceView.vrz = TrialEditorTarget.vz;
    CameraReferenceView.vpx = TrialEditorEye.vx;
    CameraReferenceView.vpy = TrialEditorEye.vy;
    CameraReferenceView.vpz = TrialEditorEye.vz + TrialEditorZoom;
    UpdateTrialEditorView();

    setPolyF4(&TrialEditorCursorQuad);
    setRGB0(&TrialEditorCursorQuad, 239, 0, 0);
    setSemiTrans(&TrialEditorCursorQuad, 1);
    TrialEditorCursorCorners[0].vx = -1000;
    TrialEditorCursorCorners[0].vz = 1000;
    TrialEditorCursorCorners[1].vx = 1000;
    TrialEditorCursorCorners[1].vz = 1000;
    TrialEditorCursorCorners[2].vx = -1000;
    TrialEditorCursorCorners[2].vz = -1000;
    TrialEditorCursorCorners[3].vx = 1000;
    TrialEditorCursorCorners[3].vz = -1000;
    setVector(&TrialEditorCursorWorldPosition, -15500, 0, 15500);
}
