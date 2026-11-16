#include "story_resource.h"
#include "memory.h"

void LoadStoryTextureArchive(char *path)
{
    StoryTextureArchive *archive = LoadFile(path);

    UploadStoryTextureArchive(archive);
    vfree(archive);
}
