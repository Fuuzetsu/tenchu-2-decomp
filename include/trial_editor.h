#ifndef TENCHU2_TRIAL_EDITOR_H
#define TENCHU2_TRIAL_EDITOR_H

#include "trial_map.h"
#include "trial_ai.h"

extern unsigned char *TrialEditorActorKinds[]; /* Per-map, 255-terminated lists. */
extern short TrialEditorCursor[2]; /* Column and row in the 32x32 map. */

void PackTrialMap(void);
unsigned char FindTrialEditorActorKind(unsigned char kind);
void ApplyTrialTerrainVariant(TrialMapCell *cell, TrialTerrainGroup *group);
int CycleTrialTerrainVariant(TrialMapCell *cell, short reverse);
void GetTrialEditorCursorPosition(VECTOR *position);
void RotateTrialEditorVectorY(VECTOR *input, VECTOR *output, short angle);
void RotateTrialEditorVectorX(VECTOR *input, VECTOR *output, short angle);
short GetTrialPatrolPosition(short placement, short steps, short *column,
                             short *row);

#endif
