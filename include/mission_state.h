#ifndef TENCHU2_MISSION_STATE_H
#define TENCHU2_MISSION_STATE_H

enum {
    CAMPAIGN_CHARACTER_COUNT = 3,
    CAMPAIGN_MISSION_SLOTS = 11
};

/* Campaign map resources, named from mission links, briefings and event data.
 * These are separate from trial themes, mission selections and event resources.
 * Row 7 exists in map tables but has no confirmed scene/mission identity. */
enum GameMap {
    GAME_MAP_TRAINING_VILLAGE = 0,
    GAME_MAP_TRAINING_TEST = 1,
    GAME_MAP_THIEVES_VILLAGE = 2,
    GAME_MAP_BANDIT_VILLAGE = 3,
    GAME_MAP_GOHDA_CASTLE = 4,
    GAME_MAP_KEI_RESCUE = 5,
    GAME_MAP_SHADOW_PURSUIT = 6,
    GAME_MAP_TODA_WAR_CAMP = 8,
    GAME_MAP_DEMON_MOUNTAIN = 9,
    GAME_MAP_KUBON_ISLAND = 10,
    GAME_MAP_ISLAND_FORT = 11,
    GAME_MAP_LABOR_SHORTAGE = 12,
    GAME_MAP_SECRET_HARBOR = 13,
    GAME_MAP_QUARANTINE_VILLAGE = 14,
    GAME_MAP_TEMPLE_OF_DREAMS = 15,
    GAME_MAP_CHERRY_TREE_HILL = 16,
    GAME_MAP_NINJA_VILLAGE_RAID = 17,
    GAME_MAP_BAMBOO_FOREST = 18,
    GAME_MAP_KANSEN_CAVERNS = 19,
    GAME_MAP_SEA_BATTLE_BRIEFING = 20, /* Prebattle events E52/E53. */
    GAME_MAP_SEA_BATTLE = 21,
    GAME_MAP_FIRE_DEMON = 22,
    GAME_MAP_FINAL_DAWN = 23, /* Shared final area in all three campaigns. */
    GAME_MAP_COUNT = 24
};

/* Selected SequenceRecords indices used by gameplay/engine exceptions.
 * Names follow the character's linked mission chain, objective and target.
 * These are phase IDs, not map IDs or event-resource numbers. The final-dawn
 * event remains a numeric boundary: >93 is not limited to Rikimaru's rows. */
enum CampaignSequence {
    SEQUENCE_RIKIMARU_TRAINING_VILLAGE = 1,
    SEQUENCE_RIKIMARU_TODA_CAMP_REACH = 28,
    SEQUENCE_RIKIMARU_TODA_CAMP_WEAKEN = 30,
    SEQUENCE_RIKIMARU_SECRET_HARBOR_REACH = 47,
    SEQUENCE_RIKIMARU_YUKI_FIGHT = 58,
    SEQUENCE_RIKIMARU_VILLAGE_DEFENSE = 64,
    SEQUENCE_RIKIMARU_BAMBOO_FOREST_REACH = 72,
    SEQUENCE_RIKIMARU_BYAKKO_FIGHT = 74,
    SEQUENCE_RIKIMARU_KANSEN_CAVERNS_REACH = 79,
    SEQUENCE_RIKIMARU_FINAL_DAWN_REACH = 92,
    SEQUENCE_RIKIMARU_FINAL_DAWN_EVENT = 93,
    SEQUENCE_RIKIMARU_FINAL_DAWN_WEAKEN = 94,
    SEQUENCE_RIKIMARU_KAGAMI_FIGHT = 96,
    SEQUENCE_AYAME_TRAINING_VILLAGE = 102,
    SEQUENCE_AYAME_TODA_CAMP_REACH_UNSEEN = 128,
    SEQUENCE_AYAME_QUARANTINE_VILLAGE_REACH = 144,
    SEQUENCE_AYAME_QUARANTINE_VILLAGE_FIGHT = 147,
    SEQUENCE_AYAME_FINAL_DAWN_FIGHT = 179,
    SEQUENCE_TATSUMARU_SHADOW_PURSUIT_REACH = 189,
    SEQUENCE_TATSUMARU_TODA_FIGHT = 200,
    SEQUENCE_TATSUMARU_TODA_CAMP_RESULTS = 207,
    SEQUENCE_TATSUMARU_LABOR_SHORTAGE_RESULTS = 211,
    SEQUENCE_TATSUMARU_URANO_FIGHT = 216,
    SEQUENCE_TATSUMARU_FINAL_DAWN_ELIMINATE = 243,
    SEQUENCE_TATSUMARU_FINAL_DAWN_FIGHT = 245,
};

/* GAME stores 3 - the saved option; TRIAL selects NORMAL directly. Zero has
 * separate code paths/table entries but no choice in the ordinary menu. */
enum GameplayDifficulty {
    GAME_DIFFICULTY_HARD = 1,
    GAME_DIFFICULTY_NORMAL = 2,
    GAME_DIFFICULTY_EASY = 3
};

/* Campaign sequence low nibbles. Trial/editor objectives use a different set. */
enum CampaignMissionObjective {
    MISSION_OBJECTIVE_REACH = 1,
    MISSION_OBJECTIVE_REACH_UNSEEN = 2,
    MISSION_OBJECTIVE_WEAKEN = 3,
    MISSION_OBJECTIVE_DEFEAT = 4,
    MISSION_OBJECTIVE_ELIMINATE_UNSEEN = 5,
    MISSION_OBJECTIVE_ELIMINATE_ALL = 6
};

/* RunMission's signed result. The statistics record stores only its low byte;
 * failure-screen choices and the campaign dispatcher have separate meanings. */
enum CampaignMissionResult {
    MISSION_RESULT_ABANDONED = -3,
    MISSION_RESULT_DETECTED = -2,
    MISSION_RESULT_FAILED = -1,
    MISSION_RESULT_PENDING = 0,
    MISSION_RESULT_REACHED = 1,
    MISSION_RESULT_WEAKENED = 2,
    MISSION_RESULT_DEFEATED = 3,
    MISSION_RESULT_KILL_COUNT = 4,
    MISSION_RESULT_ELIMINATED = 5
};

/* Trial's failure-menu return can still enter the results path. This stored
 * byte suppresses best-run insertion and selects the failed-run menu page. */
enum TrialMissionRecordState {
    TRIAL_MISSION_RECORD_DISABLED = 255
};

typedef struct MissionStatistics {
    unsigned char objective, outcome, bosses, guards, civilians;
    unsigned char killed, stealth_kills, combat_kills, detections, innocents;
    unsigned short effort;
    int elapsed_time; /* GAME: tenths of a second; TRIAL: 30 Hz ticks. */
} MissionStatistics;

#endif
