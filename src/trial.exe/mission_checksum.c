#include "trial_menu.h"

enum {
    CHECKSUM_SEED = 64,
    METADATA_SAMPLE_WORDS = 17,
    PLACEMENT_SAMPLE_WORDS = 8
};

/* The file stores a sample checksum, not a sum of the complete 8 KiB block.
 * Include file_id through password (68 bytes), then the first 32 bytes of
 * the first and last placement. Records, terrain and most patrol data are skipped. */
unsigned int CalculateTrialMissionChecksum(const TrialEditorMission *mission)
{
    unsigned int sum = CHECKSUM_SEED;
    const unsigned int *words;
    int i;

    words = &mission->header.file_id;
    for (i = METADATA_SAMPLE_WORDS - 1; i >= 0;) {
        i--;
        sum += *words++;
    }
    words = (const unsigned int *)&mission->placements[0];
    for (i = PLACEMENT_SAMPLE_WORDS - 1; i >= 0;) {
        i--;
        sum += *words++;
    }
    words = (const unsigned int *)&mission->placements[TRIAL_MAP_PLACEMENT_COUNT - 1];
    for (i = PLACEMENT_SAMPLE_WORDS - 1; i >= 0;) {
        i--;
        sum += *words++;
    }
    return sum;
}
