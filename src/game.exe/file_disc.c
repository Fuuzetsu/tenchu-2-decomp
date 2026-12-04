#include "file.h"

unsigned int strlen(const char *string);
void *memcpy(void *destination, const void *source, unsigned int size);

int FindDiscFile(char *name)
{
    FileKey key;
    /* Original unused interval SP+0x18..0x1f; the former local's
     * type and purpose cannot be recovered from its accesses. */
    unsigned char unused_stack[8];
    int index = CdlModeSpeed;
    int first_file;
    int *header;

    if (CdDiskReady(1) != CdlComplete)
        return -1;
    CdControl(CdlSetmode, (unsigned char *)&index, 0);
    if (VolumeFileCount == 0)
    {
        for (index = 0; index < VOLUME_CACHE_PAGES; index++)
            VolumeCacheLRU[index] = index;
        VolumeCacheSlot = VolumeCacheLRU[0];
        VolumePage = (VolumeFile *)VolumeCache[VolumeCacheSlot];
        while (!CdSearchFile(&VolumeDiscFile, VolumeDiscPath))
        {
        }
        do
        {
            while (!CdControlB(CdlSeekL, (unsigned char *)&VolumeDiscFile.pos, 0))
            {
            }
            CdRead(1, (unsigned long *)VolumePage, CdlModeSpeed);
        } while (CdReadSync(0, 0) != 0);
        VolumeSector = CdPosToInt(&VolumeDiscFile.pos);
        VolumeCacheSectors[VolumeCacheSlot] = VolumeSector;
        VolumeFileCount = ((VolumeHeader *)VolumePage)->file_count;
        header = (int *)VolumePage + 3;
        VolumeDirectoryCount = *header++;
        memcpy(VolumeDirectories, header,
               VolumeDirectoryCount * sizeof(VolumeDirectory));
    }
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
    for (index = 0; index < VolumeDirectoryCount; index++)
    {
        if (VolumeDirectories[index].hash == key.directory)
            break;
    }
    first_file = index < VolumeDirectoryCount ?
        VolumeDirectories[index].first_file : VolumeFileCount;
    for (index = first_file; index < VolumeFileCount;)
    {
        int sector = CdPosToInt(&VolumeDiscFile.pos) +
            ((unsigned int)index >> VOLUME_PAGE_INDEX_BITS) + 1;
        int entry;
        int previous;

        if (sector != VolumeSector)
        {
            for (entry = 0; entry < VOLUME_CACHE_PAGES; entry++)
            {
                if (VolumeCacheSectors[VolumeCacheLRU[entry]] == sector)
                    break;
            }
            if (entry != VOLUME_CACHE_PAGES)
            {
                VolumeCacheSlot = VolumeCacheLRU[entry];
                for (previous = entry; previous > 0; previous--)
                    VolumeCacheLRU[previous] = VolumeCacheLRU[previous - 1];
                VolumeCacheLRU[0] = VolumeCacheSlot;
                VolumePage = (VolumeFile *)VolumeCache[VolumeCacheSlot];
                VolumeSector = VolumeCacheSectors[VolumeCacheSlot];
            }
            else
            {
                VolumeCacheSlot = VolumeCacheLRU[VOLUME_CACHE_PAGES - 1];
                for (previous = VOLUME_CACHE_PAGES - 1; previous > 0; previous--)
                    VolumeCacheLRU[previous] = VolumeCacheLRU[previous - 1];
                VolumeCacheLRU[0] = VolumeCacheSlot;
                VolumeSector = sector;
                VolumeCacheSectors[VolumeCacheSlot] = sector;
                CdIntToPos(sector, &VolumeSeekPosition);
                do
                {
                    while (!CdControlB(CdlSeekL, (unsigned char *)&VolumeSeekPosition, 0))
                    {
                    }
                    VolumePage = (VolumeFile *)VolumeCache[VolumeCacheSlot];
                    CdRead(1, (unsigned long *)VolumePage, CdlModeSpeed);
                } while (CdReadSync(0, 0) != 0);
            }
        }
        if (VolumePage[VOLUME_PAGE_INDEX_MASK].key.directory == key.directory &&
            VolumePage[VOLUME_PAGE_INDEX_MASK].key.name < key.name)
        {
            int next_page = index + VOLUME_PAGE_ENTRIES;
            next_page -= index & VOLUME_PAGE_INDEX_MASK;
            index = next_page;
        }
        else
        {
            for (entry = index & VOLUME_PAGE_INDEX_MASK;
                 entry < FILE_SECTOR_BYTES / sizeof(VolumeFile); entry++, index++)
            {
                if (index >= VolumeFileCount)
                    return 0;
                if (VolumePage[entry].key.directory != key.directory)
                    return 0;
                if (VolumePage[entry].key.name > key.name)
                    return 0;
                if (VolumePage[entry].key.name == key.name)
                {
                    DiscFile = VolumePage[entry];
                    DiscFile.sector += CdPosToInt(&VolumeDiscFile.pos);
                    return DiscFile.size;
                }
            }
        }
    }
    return 0;
}
