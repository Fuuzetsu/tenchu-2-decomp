#include "story_resource.h"

int sprintf(char *destination, const char *format, ...);

ModelHeader *LoadStoryClothing(char *name)
{
    char path[64];

    sprintf(path, StoryModelFormat, StoryCharacterDirectory, name);
    return LoadFile(path);
}
