#include "trial_menu.h"

void *memset(void *destination, int value, unsigned int bytes);

void ResetTrialMenuSettings(TrialMenuMissionSettings *settings)
{
    memset(settings, 0, sizeof(*settings));
    settings->records[0].time_ticks = -1;
    settings->records[1].time_ticks = -1;
    settings->records[2].time_ticks = -1;
    settings->format_version = TRIAL_MISSION_FORMAT_VERSION;
}
