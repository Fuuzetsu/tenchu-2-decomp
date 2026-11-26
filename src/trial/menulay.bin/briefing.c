#include "trial_menu_overlay.h"
#include "trial_mission.h"
#include "audio.h"

void PlayTrialMissionBriefing(TrialMenuMissionSettings *settings)
{
    int track;

    LoadXaArchive("\\TENCHU2\\XA\\NARAT_J.XA;1", TrialNarrationTracks);
    /* Retail leaves track unset for objective values outside the seven choices. */
    switch (settings->flags & TRIAL_MISSION_OBJECTIVE_MASK) {
    case 0: /* Reach the destination. */
        track = 35;
        break;
    case 1: /* Assassination: the target narration depends on the map. */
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
    case 2: track = 87; break; /* Eliminate all enemies. */
    case 3: track = 92; break; /* Escort. */
    case 4: track = 97; break; /* Protect. */
    case 5: track = 103; break; /* Espionage. */
    case 6: track = 110; break; /* Recovery. */
    }
    if (settings->flags & TRIAL_MISSION_REQUIRE_STEALTH)
        track++;
    if (settings->time_limit_seconds > 0)
        track += 2;
    PlayXaTrack((short)track);
}
