#include "map_model.h"

void *memset(void *destination, int value, unsigned int size);

int ReleaseMapModel(short index)
{
    short page;
    if ((unsigned short)index >= MAP_MODEL_SLOTS)
        return 0x4000;
    if (MapModelSlots[index].first_page == -1)
        return 0x4000;
    for (page = MapModelSlots[index].first_page;
         page < MapModelSlots[index].first_page + MapModelSlots[index].page_count;
         page++)
        MapModelPageOwners[page] = -1;
    MapModelSlots[index].first_page = -1;
    MapModelSlots[index].page_count = 0;
    MapModelSlots[index].model.header->signature = 0;
    return 0x4000;
}

void InitMapModelStorage(void)
{
    memset(MAP_MEMORY_BASE, 0, MAP_MEMORY_SIZE);
    MapModelSlots = (MapModelSlot *)MAP_MEMORY_BASE;
    MapModelData = MAP_MEMORY_BASE + 0x5c00;
    MapCellSlots = (short *)(MAP_MEMORY_BASE + 0x5ac00);
    MapModelScratch = MAP_MEMORY_BASE + 0x5cc00;
    ResidentMap = -1;
}
