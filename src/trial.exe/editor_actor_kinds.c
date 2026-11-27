#include "trial_editor.h"

/* Entries 0..8 supply the objective-specific placements; entry 9 is the map's
 * additional opponent. The rest are optional placements, followed by 255.
 * FindTrialEditorActorKind also uses this order for one-based thumbnails. */
static unsigned char TrialDojoActorKinds[] = {
    16, 17, TRIAL_PLACEMENT_KEI, TRIAL_PLACEMENT_SEKIYA, 237,
    TRIAL_PLACEMENT_DOCUMENT, 145, 146, 147, 241, 32, 33, 34, 97, 255
};
static unsigned char TrialVillageActorKinds[] = {
    16, 17, TRIAL_PLACEMENT_KEI, TRIAL_PLACEMENT_SEKIYA, 237,
    TRIAL_PLACEMENT_DOCUMENT, 145, 146, 147, 225, 55, 56, 57, 101, 255
};
static unsigned char TrialCastleActorKinds[] = {
    16, 17, TRIAL_PLACEMENT_KEI, TRIAL_PLACEMENT_SEKIYA, 237,
    TRIAL_PLACEMENT_DOCUMENT, 145, 146, 147, 240, 35, 36, 37, 97, 255
};
static unsigned char TrialMountainActorKinds[] = {
    16, 17, TRIAL_PLACEMENT_KEI, TRIAL_PLACEMENT_SEKIYA, 237,
    TRIAL_PLACEMENT_DOCUMENT, 145, 146, 147, 232, 83, 84, 85, 102, 255
};
static unsigned char TrialLakeActorKinds[] = {
    16, 17, TRIAL_PLACEMENT_KEI, TRIAL_PLACEMENT_SEKIYA, 237,
    TRIAL_PLACEMENT_DOCUMENT, 145, 146, 147, 246, 74, 75, 76, 77, 78, 111, 255
};
static unsigned char TrialIslandActorKinds[] = {
    16, 17, TRIAL_PLACEMENT_KEI, TRIAL_PLACEMENT_SEKIYA, 237,
    TRIAL_PLACEMENT_DOCUMENT, 145, 146, 147, 226, 49, 50, 51, 48, 101, 255
};
static unsigned char TrialTownActorKinds[] = {
    16, 17, TRIAL_PLACEMENT_KEI, TRIAL_PLACEMENT_SEKIYA, 237,
    TRIAL_PLACEMENT_DOCUMENT, 145, 146, 147, 224, 52, 53, 54, 58, 100, 255
};
static unsigned char TrialBambooForestActorKinds[] = {
    16, 17, TRIAL_PLACEMENT_KEI, TRIAL_PLACEMENT_SEKIYA, 237,
    TRIAL_PLACEMENT_DOCUMENT, 145, 146, 147, 228, 64, 65, 66, 67, 68, 104, 255
};
static unsigned char TrialCaveActorKinds[] = {
    16, 17, TRIAL_PLACEMENT_KEI, TRIAL_PLACEMENT_SEKIYA, 237,
    TRIAL_PLACEMENT_DOCUMENT, 145, 146, 147, 230, 69, 70, 71, 98, 255
};
static unsigned char TrialGiantShipActorKinds[] = {
    16, 17, TRIAL_PLACEMENT_KEI, TRIAL_PLACEMENT_SEKIYA, 237,
    TRIAL_PLACEMENT_DOCUMENT, 145, 146, 147, 242, 69, 70, 71, 77, 78, 102, 255
};
static unsigned char TrialWesternCastleActorKinds[] = {
    16, 17, TRIAL_PLACEMENT_KEI, TRIAL_PLACEMENT_SEKIYA, 237,
    TRIAL_PLACEMENT_DOCUMENT, 145, 146, 147, 237, 41, 42, 43, 107, 255
};
static unsigned char TrialOfficeActorKinds[] = {
    16, 17, TRIAL_PLACEMENT_KEI, TRIAL_PLACEMENT_SEKIYA, 237,
    TRIAL_PLACEMENT_DOCUMENT, 145, 146, 147, 237, 92, 91, 93, 103, 255
};

/* Same map-index order as TrialMenuMapNames. */
unsigned char *TrialEditorActorKinds[] = {
    TrialDojoActorKinds,
    TrialVillageActorKinds,
    TrialCastleActorKinds,
    TrialMountainActorKinds,
    TrialLakeActorKinds,
    TrialIslandActorKinds,
    TrialTownActorKinds,
    TrialBambooForestActorKinds,
    TrialCaveActorKinds,
    TrialGiantShipActorKinds,
    TrialWesternCastleActorKinds,
    TrialOfficeActorKinds
};
