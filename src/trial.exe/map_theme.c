#include "trial_map.h"
#include "memory.h"
#include "graphics.h"

void *memset(void *target, int value, unsigned int bytes);
int sprintf(char *target, const char *format, ...);

void LoadTrialMapTheme(short theme, short keep_layout)
{
    int i, row, column;
    unsigned short *counts;
    TrialTerrainGroup *groups;
    TrialTerrainDefinition *terrain;
    TrialObjectDefinition *objects;
    PointerBundle *textures;

    sprintf(TrialMapResourcePath, TrialMapPackFormat, TrialMapPackDirectory,
            theme + 1);
    LoadFilePack(TrialMapResourcePath);
    sprintf(TrialMapResourcePath, TrialMapListFormat, TrialMapStageDirectory,
            theme + 1, theme + 1);
    counts = LoadFile(TrialMapResourcePath);
    /* Three four-byte header records store their counts in the low halfwords. */
    groups = (TrialTerrainGroup *)(counts + 6);
    TrialTerrainModelCount = counts[0];
    MapObjectModelCount = counts[2];
    TrialTerrainGroupCount = counts[4];
    for (i = 0; i < TrialTerrainGroupCount; i++, groups++)
        TrialTerrainGroups[i] = *groups;

    sprintf(TrialMapResourcePath, TrialTerrainDefinitionFormat,
            TrialMapStageDirectory, theme + 1, theme + 1);
    terrain = (TrialTerrainDefinition *)LoadFile(TrialMapResourcePath) + 1;
    for (i = 0; i < TrialTerrainModelCount; i++, terrain++)
        TrialTerrainDefinitions[i] = *terrain;
    sprintf(TrialMapResourcePath, TrialObjectDefinitionFormat,
            TrialMapStageDirectory, theme + 1, theme + 1);
    objects = (TrialObjectDefinition *)LoadFile(TrialMapResourcePath) + 1;
    for (i = 0; i < MapObjectModelCount; i++, objects++)
        TrialObjectDefinitions[i] = *objects;

    sprintf(TrialMapResourcePath, TrialTerrainTextureFormat,
            TrialMapStageDirectory, theme + 1, theme + 1);
    textures = RelocatePointerBundle(LoadFile(TrialMapResourcePath));
    for (i = 0; i < (int)(textures->count & 0x7fffffff); i++)
        LoadTimImage((unsigned long *)textures->entries[i]);
    sprintf(TrialMapResourcePath, TrialObjectTextureFormat,
            TrialMapStageDirectory, theme + 1, theme + 1);
    textures = RelocatePointerBundle(LoadFile(TrialMapResourcePath));
    for (i = 0; i < (int)(textures->count & 0x7fffffff); i++)
        LoadTimImage((unsigned long *)textures->entries[i]);
    LoadFilePack(0);

    sprintf(TrialMapResourcePath, TrialTerrainModelFormat,
            TrialMapStageDirectory, theme + 1, theme + 1);
    TrialTerrainModelArchive = RelocatePointerBundle(LoadFile(TrialMapResourcePath));
    for (i = 0; i < (int)(TrialTerrainModelArchive->count & 0x7fffffff); i++)
        TrialTerrainSourceModels[i] = CreateModelInstance(
            (ModelHeader *)TrialTerrainModelArchive->entries[i]);
    sprintf(TrialMapResourcePath, TrialObjectModelFormat,
            TrialMapStageDirectory, theme + 1, theme + 1);
    TrialObjectModelArchive = RelocatePointerBundle(LoadFile(TrialMapResourcePath));
    for (i = 0; i < (int)(TrialObjectModelArchive->count & 0x7fffffff); i++)
        TrialMapObjectModels[i] = CreateModelInstance(
            (ModelHeader *)TrialObjectModelArchive->entries[i]);

    if (!keep_layout) {
        memset(&TrialTerrainHeaderTemplate, 0, sizeof(TrialTerrainHeaderTemplate));
        TrialTerrainHeaderTemplate.part_count = 1;
        TrialTerrainHeaderTemplate.parts[0].parent = -1;
        TrialLayoutObjectCount = 0;
    }
    TrialTerrainLighting = valloc(TRIAL_TERRAIN_LIGHT_COLUMNS * TRIAL_TERRAIN_LIGHT_ROWS *
        sizeof(*TrialTerrainLighting));
    memset(TrialTerrainLighting, 0, TRIAL_TERRAIN_LIGHT_COLUMNS * TRIAL_TERRAIN_LIGHT_ROWS *
        sizeof(*TrialTerrainLighting));
    if (!keep_layout)
        DecodeTrialMap(TrialPackedMap);
    for (row = 0; row < TRIAL_MAP_ROWS; row++)
        for (column = 0; column < TRIAL_MAP_COLUMNS; column++)
            UpdateTrialTerrainLighting(column, row, 0);
}
