#ifndef TENCHU2_MAP_OBJECT_H
#define TENCHU2_MAP_OBJECT_H

#include "model.h"
#include "graphics.h"

typedef struct MapStaticObject {
    VECTOR position;
    unsigned short kind;
    short yaw, phase, cell;
} MapStaticObject;

typedef struct MapDynamicObject {
    ModelPart part;
    VECTOR position;
    short action, state;
    union {
        struct Actor *attacker;
        ModelInstance *remnant;
    } breakage;
    short model, yaw, kind, cell;
} MapDynamicObject;

typedef struct MapObjectAction {
    ModelPart part;
    VECTOR position; /* pad retains the layout's signed angle */
    short kind, target, state, unknown6e;
} MapObjectAction;

typedef struct MapObjectBounds {
    short offset_x, offset_y, offset_z, top, half_width, half_depth;
} MapObjectBounds;

typedef struct MapObjectRow {
    short x, y, z, rotation, kind, parameter;
} MapObjectRow;

extern ModelInstance **MapObjectModels;
/* Trial keeps its model pointers in a static table rather than an allocated list. */
extern ModelInstance *TrialMapObjectModels[];
extern short MapObjectModelCount;
extern short MapStaticObjectCount, MapDynamicObjectCount, MapObjectActionCount;
extern MapObjectBounds *MapObjectDimensions;
extern MapStaticObject *MapStaticObjects;
extern MapDynamicObject *MapDynamicObjects;
extern MapObjectAction *MapObjectActions;
extern ModelPart MapFlameContact;
extern int PreviousMapFlameCollision;
extern GsSPRITE MapObjectEffectSprites[4], MapObjectSecondarySprites[3], MapObjectSprite7;
extern VECTOR MapObjectFragmentBounds[2];
extern VECTOR MapActionFragmentBounds[2];
extern int PreviousMapObjectVSync;
extern char MapObjectStringFormat[], MapObjectStageDirectory[], MapObjectDirectoryFormat[];
extern char MapObjectEffectArchive[];
extern char MapObjectLayoutFile[], MapObjectSecondLayoutFile[];
extern char MapObjectEventLayoutFile[], MapObjectSecondEventLayoutFile[];
extern char MapObjectArchive[], MapObjectSecondArchive[];
extern char MapObjectEventArchive[], MapObjectSecondEventArchive[];

void InitMapObjects(short map);
void RegisterMapObjectCollision(int object);
void UnregisterMapObjectCollision(int object);
void DrawMapObjects(int distance);
void DrawStaticMapObjects(int distance);
short IsMapObjectOnScreen(short x, short y, short z);
void UpdateMapObjectSound(VECTOR *position, int kind, short *phase);
void DrawMapObjectAnimation(VECTOR *position, short *phase, int kind);
void DrawMapObjectSprite(VECTOR *position, short *phase);
void DrawMapObjectFlame(VECTOR *position, int kind, int scale, short *phase);
void DrawDynamicMapObjects(int distance);
void DrawBreakingMapObject(MapDynamicObject *object);
ModelInstance *CreateMapObjectRemnant(MapDynamicObject *object);
void FreeMapObjectRemnant(ModelInstance *model);
void UpdateMapObjectContacts(void);
int FindMapObjectAction(short kind, short target);
void UpdateMapObjectActions(void);
void FreeMapObjects(void);

#endif
