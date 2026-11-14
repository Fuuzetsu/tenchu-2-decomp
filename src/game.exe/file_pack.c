#include "file.h"

unsigned int strlen(const char *string);

void *FindPackedFile(char *name)
{
    FileKey key;
    int index;

    if (PackedFiles == 0)
        return 0;
    for (index = strlen(name) - 1; index != 0; index--)
    {
        if (name[index] == '\\')
            break;
    }
    if (index != 0)
    {
        name[index] = 0;
        key.directory = HashFileName(name);
        name[index] = '\\';
    }
    else
    {
        index = -1;
        key.directory = 0;
    }
    key.name = HashFileName(name + (index + 1));
    for (index = 0; index < PackedFiles->count; index++)
    {
        if (PackedFiles->entries[index].key.directory == key.directory &&
            PackedFiles->entries[index].key.name == key.name)
        {
            if (index == PackedFiles->count - 1)
                DiscFile.size = FilePackSize -
                    (PackedFiles->entries[index].data - (char *)PackedFiles);
            else
                DiscFile.size = PackedFiles->entries[index + 1].data -
                                PackedFiles->entries[index].data;
            return PackedFiles->entries[index].data;
        }
    }
    return 0;
}

