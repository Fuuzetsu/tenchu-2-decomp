#ifndef TENCHU2_TRIAL_EDITOR_H
#define TENCHU2_TRIAL_EDITOR_H

#include "trial_map.h"
#include "trial_ai.h"
#include "trial_records.h"

enum TrialEditorMode {
    TRIAL_EDITOR_TERRAIN,
    TRIAL_EDITOR_ACTORS,
    TRIAL_EDITOR_PATROLS
};

enum TrialEditorCommand {
    TRIAL_EDITOR_COMMAND_CANCEL = -1,
    TRIAL_EDITOR_COMMAND_PENDING = 0,
    TRIAL_EDITOR_COMMAND_SWITCH_TOOL,
    TRIAL_EDITOR_COMMAND_SETTINGS,
    TRIAL_EDITOR_COMMAND_PLAYTEST,
    TRIAL_EDITOR_COMMAND_HELP,
    TRIAL_EDITOR_COMMAND_SAVE,
    TRIAL_EDITOR_COMMAND_EXIT
};

/* IDs and names from the resident trial placement catalog. */
enum TrialEditorPlacementKind {
    TRIAL_PLACEMENT_PLAYER = 0,
    TRIAL_PLACEMENT_MATSUNOSHIN = ACTOR_KIND_MATSUNOSHIN,
    TRIAL_PLACEMENT_KIKU = ACTOR_KIND_KIKU,
    TRIAL_PLACEMENT_KEI = ACTOR_KIND_KEI,
    TRIAL_PLACEMENT_SEKIYA = ACTOR_KIND_SEKIYA,
    TRIAL_PLACEMENT_DOCUMENT = 144,
    TRIAL_PLACEMENT_SECRET_SCROLL_1 = 145,
    TRIAL_PLACEMENT_SECRET_SCROLL_2 = 146,
    TRIAL_PLACEMENT_SECRET_SCROLL_3 = 147,
    TRIAL_PLACEMENT_SHIUNSAI = ACTOR_KIND_SHIUNSAI,
    TRIAL_PLACEMENT_UNUSED = 255
};

enum {
    TRIAL_EDITOR_REPEAT_TICKS = 11,
    TRIAL_EDITOR_PALETTE_COLUMNS = 5,
    TRIAL_EDITOR_VIEW_SIZE = 11,
    TRIAL_EDITOR_CHOICE_CAPACITY = 20,
    TRIAL_EDITOR_THUMBNAIL_COUNT = 20,
    TRIAL_EDITOR_PLACEMENT_MODEL_COUNT = 18,
    TRIAL_EDITOR_CURSOR_MODEL = 17,
    TRIAL_EDITOR_PALETTE_BUTTONS = 0x300,
    TRIAL_EDITOR_FACE_BUTTONS = 0xf000
};

/* The scene and patrol preview halve world positions and ordinary model scale.
 * GetTrialEditorCursorPosition still returns full mission-world coordinates. */
enum {
    TRIAL_EDITOR_WORLD_SCALE_SHIFT = 1,
    TRIAL_EDITOR_HEIGHT_STEP = TRIAL_TERRAIN_LEVEL_HEIGHT >> TRIAL_EDITOR_WORLD_SCALE_SHIFT,
    TRIAL_EDITOR_MODEL_SCALE = 4096 >> TRIAL_EDITOR_WORLD_SCALE_SHIFT
};

/* New and shipped missions use version 3. Loading an older signed value resets
 * actor placements; that compatibility path does not rewrite the version. */
enum { TRIAL_MISSION_FORMAT_VERSION = 3 };

/* The 8 KiB record cleared by ResetTrialMissionData; unassigned regions retain
 * their offsets without assigning meanings to their contents. */
typedef struct TrialEditorMission {
    TrialMissionHeader header;
    char title[32], author[16], password[8];
    TrialEditorMissionRecord records[3];
    short format_version;
    unsigned int checksum;
    unsigned char record_code_seeds[3];
    /* Reset clears these spans; record/card copies include them.
     * The sampled checksum skips them. */
    unsigned char unknown027f;
    TrialPackedCell packed_map[TRIAL_MAP_ROWS][TRIAL_MAP_COLUMNS];
    unsigned char unknown0a80[0x800];
    TrialMapPlacement placements[TRIAL_MAP_PLACEMENT_COUNT];
    /* Some shipped missions contain nonzero bytes here, including old paths. */
    unsigned char unknown1f50[0xb0];
} TrialEditorMission;

typedef struct TrialEditorActorChoice {
    unsigned char kind, thumbnail;
} TrialEditorActorChoice;

typedef struct TrialEditorActorDescription {
    short kind, category;
    char *name;
} TrialEditorActorDescription;

extern TrialEditorMission TrialEditorMissionData;
extern TrialEditorActorChoice TrialEditorActorChoices[TRIAL_EDITOR_CHOICE_CAPACITY];
extern short TrialEditorActorChoiceCount, TrialEditorActorChoiceIndex;
extern short TrialEditorActorChoiceColumn; /* Selected column in the five-icon strip. */
extern short TrialEditorChoiceRepeatTicks;
extern short TrialEditorPatrolPlacement, TrialEditorPatrolFacing;
extern short TrialEditorPatrolPreviewStep, TrialEditorPatrolPreviewDirection;
extern short TrialEditorSkipCursor;

extern unsigned char *TrialEditorActorKinds[TRIAL_MAP_COUNT]; /* Each list ends at 255. */
extern short TrialEditorCursor[2]; /* Column and row in the 32x32 map. */
extern VECTOR TrialEditorEye, TrialEditorTarget;
extern SVECTOR TrialEditorRotation;
extern short TrialEditorViewDirection;
extern unsigned short TrialEditorDirectionMap[][15];
/* Raw means before camera-direction remapping, not before PadButtonMapping:
 * both streams come from ReadPadPorts, with only direction bits remapped here. */
extern unsigned short TrialEditorRawInput, TrialEditorRawPressedInput;
extern unsigned short TrialEditorInput, TrialEditorHeldInput, TrialEditorPressedInput;
extern short TrialEditorCursorMoved, TrialEditorRepeatTicks, TrialEditorMode;
extern short TrialEditorTerrainView, TrialEditorCellEdited;
extern TrialMapCell TrialEditorTerrainBrush; /* Retained paint/selection template. */
extern short TrialEditorTerrainGroupIndex;
extern short TrialEditorTerrainColumn; /* Selected column in the five-icon strip. */
extern short TrialEditorTerrainChanged; /* Requests lighting at the current cursor. */
extern TrialMapCell TrialEditorTerrainPreview;
extern short TrialEditorPitchStep, TrialEditorYawStep, TrialEditorTiltYawStep;
extern short TrialEditorZoomStep, TrialEditorZoom;
extern short TrialEditorTargetZoom, TrialEditorTargetPitch, TrialEditorTargetYaw;
extern short TrialEditorVisibleOrigin[2]; /* First column/row of the 11x11 view. */
extern short TrialEditorResetTicks;
extern GsBG *TrialEditorHelpBackground;
extern char TrialEditorMenuExecutable[];
extern TrialEditorActorDescription TrialEditorActorDescriptions[];
extern short TrialEditorHeightLevels[8];
extern short TrialEditorHeightBarCounts[8];
extern GsSPRITE *TrialEditorHeightSprites[2], *TrialEditorModeSprites[2];
extern GsSPRITE *TrialEditorPaletteBackground, *TrialEditorButtonHints[10];
extern GsSPRITE *TrialEditorActorThumbnails[TRIAL_EDITOR_THUMBNAIL_COUNT], *TrialEditorPaletteCursor;
extern GsSPRITE *TrialEditorCommandHighlight, *TrialEditorCommandLabels[7];
extern GsSPRITE *TrialEditorHeightIcons[11], *TrialEditorHeightBackdrop;
extern ModelInstance *TrialEditorPatrolMarkerModel, *TrialEditorRouteModels[7];
extern ModelInstance *TrialEditorPlacementModels[TRIAL_EDITOR_PLACEMENT_MODEL_COUNT];
extern PointerBundle *TrialEditorRouteModelArchive, *TrialEditorPlacementModelArchive;
extern char *TrialEditorTerrainLabels;
extern void *TrialEditorFogImageData;
/* The extent follows the module layout; formatting remains unchecked. */
extern char TrialEditorResourcePath[TRIAL_RESOURCE_PATH_BYTES];
extern short TrialEditorResume, TrialEditorCommandSelection;
/* Only element zero is updated by the command menu; the tail is retained.
 * The direction table's unchecked final-row index 15 also reaches element zero
 * when all four direction bits are set. Drawing uses direct label indices. */
extern short TrialEditorCommandLabelIndices[6];
/* Initialized on a fresh editor entry; no other direct overlay accesses found. */
extern VECTOR TrialEditorAuxiliaryVector0, TrialEditorAuxiliaryVector1;
extern SVECTOR TrialEditorAuxiliaryRotation;
extern POLY_F4 TrialEditorCursorQuad;
extern SVECTOR TrialEditorCursorCorners[4];
extern VECTOR TrialEditorCursorWorldPosition;
extern short TrialEditorCursorSlopeHeights[3][4];
extern VECTOR TrialEditorPlacementScale, TrialEditorDocumentScale;
extern ModelInstance TrialEditorDrawModel;
extern ModelHeader TrialEditorTerrainHeader;
/* Owner retains the interval for 44 faces; copies use the source model count. */
extern ModelFace TrialEditorTerrainFaces[];
extern short TrialEditorPaletteRotation;
extern VECTOR TrialEditorPreviewScale, TrialEditorTerrainPaletteScale;
extern VECTOR TrialEditorLowObjectPreviewScale;
extern short TrialEditorRouteIconOffsets[4][2];
/* Opaque resident SDK entry at 80063030, distinct from RotMatrix. Its original
 * library name/order has not yet been established; this caller uses SVECTOR. */
MATRIX *SdkBuildEulerMatrix(SVECTOR *rotation, MATRIX *matrix);

void PackTrialMap(void);
void InitTrialEditor(short map);
void FreeTrialEditor(short result);
void BuildTrialEditorActorChoices(void);
void ShowTrialEditorHelp(void);
short ConfirmTrialEditorSave(void);
short UpdateTrialEditorCommands(void);
short UpdateTrialEditorTools(void);
void DrawTrialEditorScene(void);
void DrawTrialEditorCursor(void);
void DrawTrialEditorPanels(void);
void DrawTrialEditorPlacement(ModelPart *part, TrialMapCell *cell);
void DrawTrialEditorPatrol(short editing);
void UpdateTrialEditorVisibleOrigin(void);
int GetTrialEditorHeightIndex(short heights);
void DrawTrialEditorBorder(RECT *rect, CVECTOR *color, short depth);
void DrawTrialPatrolLine(short x0, short y0, short x1, short y1, short depth);
void DrawTrialPlacementDot(TrialMapPlacement *placement, short x, short y);
void DrawTrialEditorHUD(void);
void DrawTrialEditorActorPalette(void);
void DrawTrialEditorTerrainPalette(void);
void ResetTrialMissionData(void);
int ResetTrialMissionPlacements(short reset);
unsigned char FindTrialEditorActorKind(unsigned char kind);
void ApplyTrialTerrainVariant(TrialMapCell *cell, TrialTerrainGroup *group);
int CycleTrialTerrainVariant(TrialMapCell *cell, short reverse);
void GetTrialEditorCursorPosition(VECTOR *position);
void RotateTrialEditorVectorY(VECTOR *input, VECTOR *output, short angle);
void RotateTrialEditorVectorX(VECTOR *input, VECTOR *output, short angle);
short GetTrialPatrolPosition(short placement, short steps, short *column,
                             short *row);
short CanTrialPatrolStep(short direction, short column, short row);
void ValidateTrialPatrols(void);
void UpdateTrialEditorView(void);
unsigned short RemapTrialEditorInput(unsigned short input);
void ControlTrialEditorCamera(short only_when_moving);
void MoveTrialEditorCursor(void);
short FindFreeTrialPlacement(void);
short FindTrialPlacementKind(unsigned char kind);
int ControlTrialEditorTools(TrialMapCell *cell);
void EditTrialActors(TrialMapCell *cell);
void EditTrialTerrain(TrialMapCell *cell);
short CanPlaceTrialTerrain(short column, short row, short kind);
void EditTrialPatrol(TrialMapCell *cell);

#endif
