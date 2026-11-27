#include "item.h"
#include "save_state.h"

int MissionMapRevealed = 0;
unsigned char *MapExplorationBits = SaveState->map_exploration;
short ItemSelectionRow = 0;
int MissionMapRevealProgress = 0;
int MissionMapLastDrawTick = 0;
