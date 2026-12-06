#include "map_model.h"

void *memset(void *destination, int value, unsigned int size);

int ReleaseMapModel(short index)
{
    short page;
    if ((unsigned short)index >= MAP_MODEL_SLOTS)
        return MAP_CELL_NOT_RESIDENT;
    if (MapModelSlots[index].first_page == MAP_MODEL_NO_PAGE)
        return MAP_CELL_NOT_RESIDENT;
    for (page = MapModelSlots[index].first_page;
         page < MapModelSlots[index].first_page + MapModelSlots[index].page_count;
         page++)
        MapModelPageOwners[page] = MAP_PAGE_NO_OWNER;
    MapModelSlots[index].first_page = MAP_MODEL_NO_PAGE;
    MapModelSlots[index].page_count = 0;
    MapModelSlots[index].model.header->signature = 0;
    return MAP_CELL_NOT_RESIDENT;
}

void InitMapModelStorage(void)
{
    memset(MAP_MEMORY_BASE, 0, MAP_MEMORY_SIZE);
    MapModelSlots = (MapModelSlot *)MAP_MEMORY_BASE;
    MapModelData = MAP_MEMORY_BASE + MAP_MODEL_DATA_OFFSET;
    MapCellSlots = (short *)(MAP_MEMORY_BASE + MAP_CELL_SLOT_OFFSET);
    MapModelScratch = MAP_MEMORY_BASE + MAP_MODEL_SCRATCH_OFFSET;
    ResidentMap = -1;
}
