#include "file.h"
#include "memory.h"

short LoadFilePack(char *name)
{
    /* The original reserves SP+0x10..0x5f without accessing it.
     * The former local's type and purpose are unknown. */
    unsigned char unused_stack[80];
    int index;

    if (name == 0 && PackedFiles != 0)
        vfree(PackedFiles);
    PackedFiles = 0;
    if (name == 0 || name == (char *)-1)
        return 0;
    if (!FileExists(name) || DiscFile.size > vsize(0) - 0x4000u)
        return 0;
    PackedFiles = LoadFile(name);
    FilePackSize = DiscFile.size;
    for (index = 0; index < PackedFiles->count; index++)
        PackedFiles->entries[index].data = (char *)
            ((unsigned int)PackedFiles->entries[index].data + (unsigned int)PackedFiles + 4);
    return PackedFiles->count;
}
