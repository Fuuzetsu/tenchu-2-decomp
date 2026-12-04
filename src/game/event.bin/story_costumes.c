#include "story_resource.h"

/* Substitution is limited to the thirteen playable-character model variants.
 * The loader chooses which entries to use from the selected character and
 * equipment flag; retain the other entries as shipped. */
short StoryCostumeModels[STORY_COSTUME_MODEL_COUNT] = {
    STORY_MODEL_AYAMEA, STORY_MODEL_AYAMEA,
    STORY_MODEL_RIKIA2, STORY_MODEL_RIKIA, STORY_MODEL_RIKIA2,
    STORY_MODEL_RIKIA, STORY_MODEL_TATUA, STORY_MODEL_TATUA_M,
    STORY_MODEL_TATUA, STORY_MODEL_TATUA_M, STORY_MODEL_TATUA,
    STORY_MODEL_RIKIA3, STORY_MODEL_RIKIA3
};
