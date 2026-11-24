#include "file.h"
#include "graphics.h"
#include "map_model.h"
#include "model_draw.h"
#include "sequence.h"

int sprintf(char *destination, const char *format, ...);
char *strcat(char *destination, const char *source);
char *strrchr(const char *string, int character);

void LoadMapTextures(short map)
{
    if (map == -1) {
        ResidentMap = map;
        return;
    }
    sprintf(MapResourcePath, MapDirectoryFormat, MapStageDirectory, map);
    strrchr(MapResourcePath, '\\')[1] = 0;
    if (ResidentMap != map) {
        strcat(MapResourcePath, MapTextureArchive);
        LoadTimBundle(LoadFile(MapResourcePath));
    }
    if (MapSettings[map].flags & MAP_SKY) {
        strrchr(MapResourcePath, '\\')[1] = 0;
        if (CurrentSequence == 16 || CurrentSequence == 17 ||
            CurrentSequence == 186 || CurrentSequence == 117 || CurrentSequence == 26)
            strcat(MapResourcePath, MapAlternateBackgroundArchive);
        else
            strcat(MapResourcePath, MapBackgroundArchive);
        LoadTimBundle(LoadFile(MapResourcePath));
    }
    ModelDepthLimit = MapSettings[map].draw_distance >> 4;
}
