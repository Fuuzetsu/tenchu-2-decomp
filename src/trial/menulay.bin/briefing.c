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
        track = TRIAL_NARRATION_REACH;
        break;
    case TRIAL_OBJECTIVE_ASSASSINATE:
        /* The target narration depends on the map. */
        track = TRIAL_NARRATION_ASSASSINATE;
        switch (settings->map) {
        case TRIAL_MAP_DOJO: track += 36; break;
        case TRIAL_MAP_CASTLE: track += 8; break;
        case TRIAL_MAP_MOUNTAIN: track += 12; break;
        case TRIAL_MAP_LAKE: track += 28; break;
        case TRIAL_MAP_ISLAND: track += 20; break;
        case TRIAL_MAP_TOWN: track += 4; break;
        case TRIAL_MAP_BAMBOO_FOREST: track += 16; break;
        case TRIAL_MAP_CAVE: track += 24; break;
        case TRIAL_MAP_GIANT_SHIP: track += 32; break;
        case TRIAL_MAP_WESTERN_CASTLE:
        case TRIAL_MAP_OFFICE: track += 40; break;
        }
        break;
    case TRIAL_OBJECTIVE_ELIMINATE_ALL: track = TRIAL_NARRATION_ELIMINATE_ALL; break;
    case TRIAL_OBJECTIVE_ESCORT: track = TRIAL_NARRATION_ESCORT; break;
    case TRIAL_OBJECTIVE_PROTECT: track = TRIAL_NARRATION_PROTECT; break;
    case TRIAL_OBJECTIVE_ESPIONAGE: track = TRIAL_NARRATION_ESPIONAGE; break;
    case TRIAL_OBJECTIVE_RECOVER: track = TRIAL_NARRATION_RECOVER; break;
    }
    if (settings->flags & TRIAL_MISSION_REQUIRE_STEALTH)
        track++;
    if (settings->time_limit_seconds > 0)
        track += 2;
    PlayXaTrack((short)track);
}
