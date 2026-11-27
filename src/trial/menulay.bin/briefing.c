#include "trial_menu_overlay.h"
#include "trial_mission.h"
#include "audio.h"

void PlayTrialMissionBriefing(TrialMenuMissionSettings *settings)
{
    int track;

    LoadXaArchive("\\TENCHU2\\XA\\NARAT_J.XA;1", TrialNarrationTracks);
    /* Retail leaves track unset for objective values outside the seven choices. */
    switch (settings->flags & TRIAL_MISSION_OBJECTIVE_MASK) {
    case TRIAL_OBJECTIVE_REACH:
        track = 35;
        break;
    case TRIAL_OBJECTIVE_ASSASSINATE:
        /* The target narration depends on the map. */
        track = 42;
        switch (settings->map) {
        case 0: track += 36; break; /* Dojo. */
        case 2: track += 8; break; /* Castle. */
        case 3: track += 12; break; /* Mountain. */
        case 4: track += 28; break; /* Lake. */
        case 5: track += 20; break; /* Island. */
        case 6: track += 4; break; /* Town. */
        case 7: track += 16; break; /* Bamboo forest. */
        case 8: track += 24; break; /* Cave. */
        case 9: track += 32; break; /* Ship. */
        case 10:
        case 11: track += 40; break; /* Western castle and office. */
        }
        break;
    case TRIAL_OBJECTIVE_ELIMINATE_ALL: track = 87; break;
    case TRIAL_OBJECTIVE_ESCORT: track = 92; break;
    case TRIAL_OBJECTIVE_PROTECT: track = 97; break;
    case TRIAL_OBJECTIVE_ESPIONAGE: track = 103; break;
    case TRIAL_OBJECTIVE_RECOVER: track = 110; break;
    }
    if (settings->flags & TRIAL_MISSION_REQUIRE_STEALTH)
        track++;
    if (settings->time_limit_seconds > 0)
        track += 2;
    PlayXaTrack((short)track);
}
