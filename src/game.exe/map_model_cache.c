#include "map_model.h"

void *memcpy(void *destination, const void *source, unsigned int size);
void *memmove(void *destination, const void *source, unsigned int size);

/* Matrix translations contain three words; this view accesses XYZ only. */
static inline VECTOR *MapModelTranslation(MapModelSlot *slot)
{
    return (VECTOR *)slot->model.root.coord.coord.t;
}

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
        MapModelTranslation(&MapModelSlots[slot])->vx =
            (MapOriginX + (x << MAP_CELL_SHIFT) + MAP_CELL_HALF_UNITS) * MAP_COORDINATE_SCALE;
        MapModelTranslation(&MapModelSlots[slot])->vz =
            (MapOriginZ + (z << MAP_CELL_SHIFT) + MAP_CELL_HALF_UNITS) * MAP_COORDINATE_SCALE;
        if (ResidentMap == GAME_MAP_GOHDA_CASTLE)
            MapModelTranslation(&MapModelSlots[slot])->vy =
                (MapOriginY - y * MAP_CASTLE_CELL_HEIGHT_UNITS - MAP_CASTLE_CELL_HEIGHT_UNITS / 2) * MAP_COORDINATE_SCALE;
        else
            MapModelTranslation(&MapModelSlots[slot])->vy =
                (MapOriginY - (y << MAP_CELL_SHIFT) - MAP_CELL_HALF_UNITS) * MAP_COORDINATE_SCALE;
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
                        MapModelTranslation(&MapModelSlots[slot])->vx =
                            (MapOriginX + (x << MAP_CELL_SHIFT) + MAP_CELL_HALF_UNITS) * MAP_COORDINATE_SCALE;
                        MapModelTranslation(&MapModelSlots[slot])->vz =
                            (MapOriginZ + (z << MAP_CELL_SHIFT) + MAP_CELL_HALF_UNITS) * MAP_COORDINATE_SCALE;
                        if (ResidentMap == GAME_MAP_GOHDA_CASTLE)
                            MapModelTranslation(&MapModelSlots[slot])->vy =
                                (MapOriginY - y * MAP_CASTLE_CELL_HEIGHT_UNITS - MAP_CASTLE_CELL_HEIGHT_UNITS / 2) * MAP_COORDINATE_SCALE;
                        else
                            MapModelTranslation(&MapModelSlots[slot])->vy =
                                (MapOriginY - (y << MAP_CELL_SHIFT) - MAP_CELL_HALF_UNITS) * MAP_COORDINATE_SCALE;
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
