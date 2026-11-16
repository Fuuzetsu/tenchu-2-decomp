#include "story_resource.h"

int LookupStoryMap(short resource)
{
    int index;

    for (index = 0; StoryMapTable[index] != resource; index += 2)
        ;
    return StoryMapTable[index + 1];
}
