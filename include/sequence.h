#ifndef TENCHU2_SEQUENCE_H
#define TENCHU2_SEQUENCE_H

#include "mission_state.h"

enum {
    SEQUENCE_KIND_MASK = 0xf0,
    SEQUENCE_OBJECTIVE_MASK = 0x0f,
    MISSION_TITLE_COUNT = 12
};

/* Screen/dispatcher results, distinct from RunMission's objective outcomes.
 * FINISHED permits a save at the next mission entry; CONTINUE bypasses it.
 * An event's CONTINUE also skips following event/movie records. */
enum CampaignSequenceResult {
    SEQUENCE_RESULT_ABORT = -3,
    SEQUENCE_RESULT_RETURN_TO_MENU = -2,
    SEQUENCE_RESULT_RETRY = -1,
    SEQUENCE_RESULT_FINISHED = 0,
    SEQUENCE_RESULT_CONTINUE = 1
};

/* High nibble selects the phase; mission low nibble selects its objective. */
enum SequenceKind {
    SEQUENCE_INTRODUCTION = 0x00,
    SEQUENCE_EVENT = 0x10,
    SEQUENCE_MOVIE = 0x20,
    SEQUENCE_MISSION_PHASE = 0x30,
    SEQUENCE_REACH = SEQUENCE_MISSION_PHASE | MISSION_OBJECTIVE_REACH,
    SEQUENCE_REACH_UNSEEN = SEQUENCE_MISSION_PHASE | MISSION_OBJECTIVE_REACH_UNSEEN,
    SEQUENCE_WEAKEN = SEQUENCE_MISSION_PHASE | MISSION_OBJECTIVE_WEAKEN,
    SEQUENCE_DEFEAT = SEQUENCE_MISSION_PHASE | MISSION_OBJECTIVE_DEFEAT,
    SEQUENCE_ELIMINATE_UNSEEN =
        SEQUENCE_MISSION_PHASE | MISSION_OBJECTIVE_ELIMINATE_UNSEEN,
    SEQUENCE_ELIMINATE_ALL =
        SEQUENCE_MISSION_PHASE | MISSION_OBJECTIVE_ELIMINATE_ALL,
    SEQUENCE_RESULTS = 0x40
};

typedef struct SequenceRecord {
    unsigned short kind, resource, next;
    short failure;
    /* Reach: X/Y/Z/radius in map cells; weaken/defeat: three actor kinds;
     * eliminate unseen: required kill count in parameters[0]. */
    short parameters[4];
} SequenceRecord;

typedef struct MissionArea {
    short map, character;
} MissionArea;

typedef struct MissionTitle {
    unsigned char map, image;
} MissionTitle;

extern SequenceRecord SequenceRecords[];
extern short MissionSequenceStarts[][CAMPAIGN_MISSION_SLOTS];
extern short CurrentSequence, CurrentCharacter, CurrentResource, CurrentMap;
extern MissionArea PreviousMissionArea;
extern MissionTitle MissionTitles[][MISSION_TITLE_COUNT];
extern char MissionTitleFormat[], GameImageDirectory[];

int RunCampaign(void);
short RunIntroduction(void);
short RunMovieSequence(void);
short RunEventSequence(void);
short RunResults(short dim_only);
short RunMissionFailure(void);
short RunMission(void);
extern char EventModulePath[];
int RunEventModule(void);
void PrepareMissionArea(void);

#endif
