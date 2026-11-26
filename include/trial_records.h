#ifndef TENCHU2_TRIAL_RECORDS_H
#define TENCHU2_TRIAL_RECORDS_H

/* Three retained best runs per mission. Negative time marks an empty slot;
 * ranking compares time divided by three (tenths), then signed effort.
 * Names hold four Shift-JIS characters and need not have a terminating zero. */
typedef struct TrialEditorMissionRecord {
    int time_ticks;
    short effort;
    unsigned char character, stealth_kills;
    char name[8];
} TrialEditorMissionRecord;

#endif
