#ifndef TENCHU2_SEQUENCE_H
#define TENCHU2_SEQUENCE_H

typedef struct SequenceRecord {
    unsigned short kind, resource;
    short next, failure;
    short parameters[4];
} SequenceRecord;

extern SequenceRecord SequenceRecords[];
extern short CurrentSequence;

#endif
