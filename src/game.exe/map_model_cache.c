#include "map_model.h"

void *memcpy(void *destination, const void *source, unsigned int size);
void *memmove(void *destination, const void *source, unsigned int size);

int CacheMapModel(int bytes, short x, short y, short z)
{
    short slot, page, end, moved;
    /* Exact page multiples still reserve one extra page. */
    short pages = (bytes >> MAP_MODEL_PAGE_SHIFT) + 1;

    for (slot = 0; slot < MAP_MODEL_SLOTS; slot++)
        if (MapModelSlots[slot].first_page == MAP_MODEL_NO_PAGE)
            break;
    if (slot >= MAP_MODEL_SLOTS)
        return MAP_CELL_NO_MODEL_SLOT;

    for (page = 0; page < MAP_MODEL_PAGES; page++) {
        if (MapModelPageOwners[page] != MAP_PAGE_NO_OWNER) {
            page += MapModelSlots[MapModelPageOwners[page]].page_count - 1;
            continue;
        }
        if (page + pages > MAP_MODEL_PAGES)
            break;
        for (end = page + 1; end < page + pages; end++)
            if (MapModelPageOwners[end] != MAP_PAGE_NO_OWNER)
                break;
        if (end < page + pages) {
            page = page + pages - 1;
            continue;
        }

        /* The first search found an empty run without moving any models. */
        memcpy(MapModelData + (page << MAP_MODEL_PAGE_SHIFT), MapModelScratch, bytes);
        for (end = page; end < page + pages; end++)
            MapModelPageOwners[end] = slot;
        InitMapModel(&MapModelSlots[slot].model,
                     (ModelHeader *)(MapModelData + page * MAP_MODEL_PAGE_SIZE));
        /* This vector view accesses only the three translation words. */
        ((VECTOR *)MapModelSlots[slot].model.root.coord.coord.t)->vx =
            (MapOriginX + (x << 4) + 8) * 1000;
        ((VECTOR *)MapModelSlots[slot].model.root.coord.coord.t)->vz =
            (MapOriginZ + (z << 4) + 8) * 1000;
        if (ResidentMap == GAME_MAP_GOHDA_CASTLE)
            ((VECTOR *)MapModelSlots[slot].model.root.coord.coord.t)->vy =
                (MapOriginY - y * 6 - 3) * 1000;
        else
            ((VECTOR *)MapModelSlots[slot].model.root.coord.coord.t)->vy =
                (MapOriginY - (y << 4) - 8) * 1000;
        MapModelSlots[slot].first_page = page;
        MapModelSlots[slot].page_count = pages;
        MapModelSlots[slot].model.header->signature = 0;
        return slot;
    }

    /* A trailing gap is not reconsidered after the last block is moved. */
    for (page = 0; page < MAP_MODEL_PAGES; page++) {
        if (MapModelPageOwners[page] == MAP_PAGE_NO_OWNER) {
            for (end = page + 1; end < MAP_MODEL_PAGES; end++) {
                if (MapModelPageOwners[end] != MAP_PAGE_NO_OWNER) {
                    if ((short)(end - page) >= pages) {
                        /* Use the gap before this occupied model. */
                        memcpy(MapModelData + (page << MAP_MODEL_PAGE_SHIFT), MapModelScratch, bytes);
                        for (end = page; end < page + pages; end++)
                            MapModelPageOwners[end] = slot;
                        InitMapModel(&MapModelSlots[slot].model,
                                     (ModelHeader *)(MapModelData + page * MAP_MODEL_PAGE_SIZE));
                        ((VECTOR *)MapModelSlots[slot].model.root.coord.coord.t)->vx =
                            (MapOriginX + (x << 4) + 8) * 1000;
                        ((VECTOR *)MapModelSlots[slot].model.root.coord.coord.t)->vz =
                            (MapOriginZ + (z << 4) + 8) * 1000;
                        if (ResidentMap == GAME_MAP_GOHDA_CASTLE)
                            ((VECTOR *)MapModelSlots[slot].model.root.coord.coord.t)->vy =
                                (MapOriginY - y * 6 - 3) * 1000;
                        else
                            ((VECTOR *)MapModelSlots[slot].model.root.coord.coord.t)->vy =
                                (MapOriginY - (y << 4) - 8) * 1000;
                        MapModelSlots[slot].first_page = page;
                        MapModelSlots[slot].page_count = pages;
                        MapModelSlots[slot].model.header->signature = 0;
                        return slot;
                    }
                    moved = MapModelPageOwners[end];
                    memmove(MapModelData + page * MAP_MODEL_PAGE_SIZE,
                            MapModelData + end * MAP_MODEL_PAGE_SIZE,
                            MapModelSlots[moved].page_count * MAP_MODEL_PAGE_SIZE);
                    RebaseMapModel(&MapModelSlots[moved].model,
                                  (ModelHeader *)(MapModelData + page * MAP_MODEL_PAGE_SIZE),
                                  MapModelData + end * MAP_MODEL_PAGE_SIZE);
                    for (; end < MapModelSlots[moved].first_page +
                                 MapModelSlots[moved].page_count; end++)
                        MapModelPageOwners[end] = MAP_PAGE_NO_OWNER;
                    for (end = page; end < page + MapModelSlots[moved].page_count; end++)
                        MapModelPageOwners[end] = moved;
                    MapModelSlots[moved].first_page = page;
                    page += MapModelSlots[moved].page_count - 1;
                    break;
                }
            }
        }
    }
    return MAP_CELL_PAGE_SEARCH_FAILED;
}
