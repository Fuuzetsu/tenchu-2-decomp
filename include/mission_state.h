#ifndef TENCHU2_MISSION_STATE_H
#define TENCHU2_MISSION_STATE_H

enum {
    CAMPAIGN_CHARACTER_COUNT = 3,
    CAMPAIGN_MISSION_SLOTS = 11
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
