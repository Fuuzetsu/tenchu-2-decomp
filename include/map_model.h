#ifndef TENCHU2_MAP_MODEL_H
#define TENCHU2_MAP_MODEL_H

#include "model.h"

#define MAP_MEMORY_BASE ((unsigned char *)0x800dd000)
#define MAP_MEMORY_SIZE 0x64000
#define MAP_MODEL_SLOTS 128
#define MAP_MODEL_PAGES 1360
#define MAP_MODEL_PAGE_SIZE 256

typedef struct MapModelSlot {
    ModelInstance model;
    short first_page, page_count;
} MapModelSlot;

extern MapModelSlot *MapModelSlots;
extern unsigned char *MapModelData, *MapModelScratch;
extern short *MapCellSlots;
extern short MapModelPageOwners[MAP_MODEL_PAGES];
extern short ResidentMap;
extern short MapOriginX, MapOriginY, MapOriginZ;
extern short MapTextureAnimations[][4];

void InitMapModel(ModelInstance *model, ModelHeader *header);
void RebaseMapModel(ModelInstance *model, ModelHeader *header, void *previous);
int ReleaseMapModel(short index);
void InitMapModelStorage(void);
void InitMapTextureAnimations(short map);
int CacheMapModel(int bytes, short x, short y, short z);

#endif
