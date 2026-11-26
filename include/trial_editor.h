#ifndef TENCHU2_TRIAL_EDITOR_H
#define TENCHU2_TRIAL_EDITOR_H

#include "trial_map.h"
#include "trial_ai.h"

enum TrialEditorMode {
    TRIAL_EDITOR_TERRAIN,
    TRIAL_EDITOR_ACTORS,
    TRIAL_EDITOR_PATROLS
};

/* Three retained best runs. Negative time marks an empty slot; ranking compares
 * time divided by three (tenths), then signed effort. Names hold four Shift-JIS
 * characters and need not have a terminating zero. */
typedef struct TrialEditorMissionRecord {
    int time_ticks;
    short effort;
    unsigned char character, stealth_kills;
    char name[8];
} TrialEditorMissionRecord;

/* The 8 KiB record cleared by ResetTrialMissionData; unassigned regions retain
 * their offsets without assigning meanings to their contents. */
typedef struct TrialEditorMission {
    TrialMissionHeader header;
    char title[32], author[16], password[8];
    TrialEditorMissionRecord records[3];
    short unknown0274;
    unsigned char unknown0276[2];
    unsigned int checksum;
    unsigned char unknown027c[4];
    TrialPackedCell packed_map[32][32];
    unsigned char unknown0a80[0x800];
    TrialMapPlacement placements[20];
    unsigned char unknown1f50[0xb0];
} TrialEditorMission;

typedef struct TrialEditorActorChoice {
    unsigned char kind, thumbnail;
} TrialEditorActorChoice;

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

void PackTrialMap(void);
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
