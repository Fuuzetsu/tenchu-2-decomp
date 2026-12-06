#include "story_resource.h"

int LookupStoryMap(short resource)
{
    int index;

    for (index = STORY_MAP_RESOURCE_FIELD; StoryMapTable[index] != resource;
         index += STORY_MAP_ENTRY_SHORTS)
        ;
    return StoryMapTable[index + STORY_MAP_ID_FIELD];
}
