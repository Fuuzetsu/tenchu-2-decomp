#ifndef TENCHU2_SEQUENCE_H
#define TENCHU2_SEQUENCE_H

#include "mission_state.h"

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
extern short MissionSequenceStarts[][11];
extern short CurrentSequence, CurrentCharacter, CurrentResource, CurrentMap;
extern MissionArea PreviousMissionArea;
extern MissionTitle MissionTitles[][12];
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
