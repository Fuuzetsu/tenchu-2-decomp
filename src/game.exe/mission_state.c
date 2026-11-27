#include "actor.h"
#include "save_state.h"

/* Shared with TRIAL; this record survives executable and overlay handoffs. */
MissionStatistics *MissionStats = &SaveState->mission_statistics;
