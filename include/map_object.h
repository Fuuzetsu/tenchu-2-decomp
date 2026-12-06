#ifndef TENCHU2_MAP_OBJECT_H
#define TENCHU2_MAP_OBJECT_H

#include "model.h"
#include "graphics.h"

typedef struct MapStaticObject {
    VECTOR position;
    unsigned short kind; /* Model index, or MAP_STATIC_EFFECT plus an effect ID. */
    short yaw, phase, cell; /* phase is model pitch or effect animation state. */
} MapStaticObject;

enum MapStaticObjectFlags {
    MAP_STATIC_EFFECT = 0x8000,
    MAP_STATIC_KIND_MASK = 0x7fff
};

enum MapStaticEffect {
    MAP_DECOR_FLAME = 0,
    MAP_DECOR_VISUAL_FLAME = 1,
    MAP_DECOR_LARGE_VISUAL_FLAME = 2,
    MAP_DECOR_RISING_ANIMATION = 3,
    MAP_DECOR_PULSE_SPRITE = 4,
    MAP_DECOR_FADING_ANIMATION = 5,
    MAP_DECOR_SMALL_FLAME = 6,
    MAP_DECOR_RANDOM_SOUND = 16,
    MAP_DECOR_PERIODIC_SOUND = 17
};

/* Known GAME handler roles. Trial uses a subset with its own collision sizes
 * and no container item drops. These IDs are separate from MapActionKind. */
enum MapDynamicObjectKind {
    MAP_OBJECT_NONINTERACTIVE = -1, /* May still be drawn or moved by an action. */
    MAP_OBJECT_SLIDING_DOOR = 0,
    MAP_OBJECT_SWING_DOOR = 1,
    MAP_OBJECT_SWING_DOOR_ALT = 2,
    MAP_OBJECT_EXPLOSIVE = 4,
    MAP_OBJECT_ALARM = 5,
    MAP_OBJECT_BREAKING_FLOOR = 6,
    MAP_OBJECT_SINKING_FLOOR = 7,
    MAP_OBJECT_ROLLING = 9,
    MAP_OBJECT_BLAST_BREAKABLE = 10,
    MAP_OBJECT_ITEM_CONTAINER = 11,
    MAP_OBJECT_BREAKABLE_CONTAINER = 13, /* No item drop in either executable. */
    MAP_OBJECT_CUTTABLE = 14,
    MAP_OBJECT_RANDOM_ITEM_CONTAINER = 15,
    MAP_OBJECT_FLAME = 18,
    MAP_OBJECT_BREAKABLE_BLOCKER = 20
};

enum { MAP_OBJECT_NO_MODEL = -1 };

typedef struct MapDynamicObject {
    ModelPart part;
    VECTOR position; /* pad is rolling pitch, or a campaign flame variant. */
    /* action starts as an action index or break latch; sliding doors replace
     * it with X velocity. state holds Z velocity, yaw step or animation ticks. */
    short action, state;
    union {
        struct Actor *attacker;
        ModelInstance *remnant;
    } breakage;
    short model, yaw, kind, cell; /* Trial reuses cell for flame variant/height. */
} MapDynamicObject;

/* Action kinds describe terrain triggers and their update handlers. Dynamic
 * object kinds use a separate numbering scheme with some shared values.
 * Paired trap IDs share emission and cooldown; ALT keeps their distinct IDs
 * without assuming how the original layouts distinguish the pair. */
enum MapActionKind {
    MAP_ACTION_NONE = -1,
    MAP_ACTION_SLIDING_DOOR = 0,
    MAP_ACTION_SWING_DOOR = 1,
    MAP_ACTION_SWING_DOOR_ALT = 2,
    MAP_ACTION_ALARM = 5,
    MAP_ACTION_BREAKING_FLOOR = 6,
    MAP_ACTION_SINKING_FLOOR = 7,
    MAP_ACTION_ROLLING_OBJECT = 9,
    MAP_ACTION_SPEAR_TRAP = 10,
    MAP_ACTION_SPEAR_TRAP_ALT = 11,
    MAP_ACTION_ARROW_TRAP = 12,
    MAP_ACTION_ARROW_TRAP_ALT = 13,
    MAP_ACTION_SMOKE_TRAP = 14,
    MAP_ACTION_SMOKE_TRAP_ALT = 15,
    MAP_ACTION_FATAL_FALL = 19
};

/* Floor actions clear the trigger bit when advancing their timer; terrain
 * contact re-arms them. Trap and alarm actions retain it through cooldown. */
enum MapActionState {
    MAP_ACTION_TRIGGERED = 0x8000,
    MAP_ACTION_TICK_MASK = 0x7fff
};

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
/* Themes 2/3 fill all twelve slots up to the adjacent object definitions. */
enum { TRIAL_OBJECT_MODEL_CAPACITY = 12 };
extern ModelInstance *TrialMapObjectModels[TRIAL_OBJECT_MODEL_CAPACITY];
extern short MapObjectModelCount;
extern short MapStaticObjectCount, MapDynamicObjectCount, MapObjectActionCount;
extern MapObjectBounds *MapObjectDimensions;
extern MapStaticObject *MapStaticObjects;
extern MapDynamicObject *MapDynamicObjects;
extern MapObjectAction *MapObjectActions;
extern ModelPart MapFlameContact;
extern int PreviousMapFlameCollision;
/* The fourth primary sprite is initialized but not selected by the animation. */
extern GsSPRITE MapObjectEffectSprites[4], MapObjectFadingSprites[3], MapObjectPulseSprite;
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
