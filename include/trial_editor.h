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

/* The 8 KiB record cleared by ResetTrialMissionData; unassigned regions retain
 * their offsets without assigning meanings to their contents. */
typedef struct TrialEditorMission {
    TrialMissionHeader header;
    char title[32], author[16], password[8];
    TrialEditorMissionRecord records[3];
    short unknown0274;
    unsigned char unknown0276[2];
    unsigned int checksum;
    unsigned char record_code_seeds[3];
    unsigned char unknown027f;
    TrialPackedCell packed_map[32][32];
    unsigned char unknown0a80[0x800];
    TrialMapPlacement placements[20];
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
extern TrialEditorActorChoice TrialEditorActorChoices[];
extern short TrialEditorActorChoiceCount, TrialEditorActorChoiceIndex;
extern short TrialEditorActorChoiceColumn; /* Selected column in the five-icon strip. */
extern short TrialEditorChoiceRepeatTicks;
extern short TrialEditorPatrolPlacement, TrialEditorPatrolFacing;
extern short TrialEditorPatrolPreviewStep, TrialEditorPatrolPreviewDirection;
extern short TrialEditorSkipCursor;

extern unsigned char *TrialEditorActorKinds[]; /* Per-map, 255-terminated lists. */
extern short TrialEditorCursor[2]; /* Column and row in the 32x32 map. */
extern VECTOR TrialEditorEye, TrialEditorTarget;
extern SVECTOR TrialEditorRotation;
extern short TrialEditorViewDirection;
extern unsigned short TrialEditorDirectionMap[][15];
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
extern GsSPRITE *TrialEditorActorThumbnails[20], *TrialEditorPaletteCursor;

void PackTrialMap(void);
void BuildTrialEditorActorChoices(void);
void ShowTrialEditorHelp(void);
short UpdateTrialEditorTools(void);
void DrawTrialEditorScene(void);
void DrawTrialEditorPatrol(short editing);
void UpdateTrialEditorVisibleOrigin(void);
int GetTrialEditorHeightIndex(short heights);
void DrawTrialEditorBorder(RECT *rect, CVECTOR *color, short depth);
void DrawTrialPatrolLine(short x0, short y0, short x1, short y1, short depth);
void DrawTrialPlacementDot(TrialMapPlacement *placement, short x, short y);
void DrawTrialEditorHUD(void);
void DrawTrialEditorActorPalette(void);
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
