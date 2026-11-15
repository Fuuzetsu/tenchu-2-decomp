#ifndef TENCHU2_MAP_OBJECT_H
#define TENCHU2_MAP_OBJECT_H

#include "model.h"

typedef struct MapStaticObject MapStaticObject;
typedef struct MapDynamicObject MapDynamicObject;
typedef struct MapObjectAction MapObjectAction;

extern ModelInstance **MapObjectModels;
extern short MapObjectModelCount;
extern MapStaticObject *MapStaticObjects;
extern MapDynamicObject *MapDynamicObjects;
extern MapObjectAction *MapObjectActions;
extern ModelPart MapFlameContact;
extern int PreviousMapFlameCollision;

void DrawMapObjects(int distance);
void DrawStaticMapObjects(int distance);
void DrawDynamicMapObjects(int distance);
void UpdateMapObjectContacts(void);
void UpdateMapObjectActions(void);
void FreeMapObjects(void);

#endif
