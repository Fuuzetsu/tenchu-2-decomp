#ifndef TENCHU2_SEQUENCE_H
#define TENCHU2_SEQUENCE_H

typedef struct SequenceRecord {
    unsigned short kind, resource, next;
    short failure;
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
short RunResults(short mode);
short RunMissionFailure(void);
short RunMission(void);
extern char EventModulePath[];
int RunEventModule(void);
void PrepareMissionArea(void);

#endif
