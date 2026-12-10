#ifndef TENCHU2_ITEM_H
#define TENCHU2_ITEM_H

#include "actor.h"

enum {
    ITEM_SLOT_COUNT = 32,
    ITEM_RECLAIM_AT = ITEM_SLOT_COUNT - 2,
    ITEM_MODEL_COUNT = 32,
    COLORED_RICE_MODEL_COUNT = 5,
    ITEM_NOTIFICATION_COUNT = 4,
    ITEM_NOTIFICATION_LIFETIME = 60,
    ITEM_NOTIFICATION_BLINK_BIT = 2
};

enum {
    ITEM_SELECTION_ICON = ITEM_INVENTORY_COUNT,
    ITEM_ICON_COUNT = ITEM_INVENTORY_COUNT + 1,
    ITEM_HUD_VISIBLE_COUNT = 5
};

/* Each rice color owns one map marker; the following slot tracks the player. */
enum ItemMapMarker {
    ITEM_RICE_MARKER_COUNT = COLORED_RICE_MODEL_COUNT,
    ITEM_PLAYER_MARKER = ITEM_RICE_MARKER_COUNT,
    ITEM_MARKER_COUNT = ITEM_RICE_MARKER_COUNT + 1
};

/* Twenty explored bits per row occupy three bytes. The save keeps 48 bytes,
 * including three trailing bytes outside the fifteen visible rows. */
enum MissionMapGeometry {
    MISSION_MAP_COLUMNS = 20,
    MISSION_MAP_ROWS = 15,
    MISSION_MAP_TILE_SHIFT = 3,
    MISSION_MAP_TILE_SIZE = 1 << MISSION_MAP_TILE_SHIFT,
    MISSION_MAP_ROW_BYTES = (MISSION_MAP_COLUMNS + 7) / 8,
    MISSION_MAP_WIDTH = MISSION_MAP_COLUMNS * MISSION_MAP_TILE_SIZE,
    MISSION_MAP_HEIGHT = MISSION_MAP_ROWS * MISSION_MAP_TILE_SIZE
};

enum {
    MISSION_MAP_REVEAL_BUTTON_COUNT = 7,
    MISSION_MAP_REVEAL_GAP_TICKS = 4,
    MISSION_MAP_MARKER_BLINK_BIT = 8
};

/* Additional ItemSlot/model-table identities, outside carried inventory.
 * The pipe model is held for poison darts and hiding in water; gunshots use
 * their own identity. These are not indices in ItemHandlers. */
enum ItemObjectKind {
    ITEM_ARROW = 22,
    ITEM_PIPE_MODEL = 23,
    ITEM_SPEAR_TRAP = 24,
    ITEM_STATUS_CLOUD = 25,
    ITEM_GUNSHOT = 29,
    ITEM_KUNAI = 30,
    ITEM_UNLOCK_BOX = 31
};

/* Indices in ItemHandlers, shared by GAME and TRIAL. Disabled trial controllers
 * retain their slots. An item's inventory/model identity does not change when
 * its controller changes, such as a shuriken becoming a collectible pickup. */
enum ItemHandler {
    ITEM_HANDLER_UNASSIGNED = -1, /* Pool reset value, not a dispatch entry. */
    ITEM_HANDLER_SHURIKEN = 0,
    ITEM_HANDLER_KUNAI = 1,
    ITEM_HANDLER_CALTROPS = 2,
    ITEM_HANDLER_GRENADE = 3,
    ITEM_HANDLER_MINE = 4,
    ITEM_HANDLER_POISONED_RICE = 5,
    ITEM_HANDLER_GRAPPLE = 6,
    ITEM_HANDLER_FIRE_ARROW = 7,
    ITEM_HANDLER_COLORED_RICE = 8,
    ITEM_HANDLER_SMOKE_BOMB = 9,
    ITEM_HANDLER_POISON_DART = 10,
    ITEM_HANDLER_CONFUSION_POWDER = 11,
    ITEM_HANDLER_FIRE_BREATH = 12,
    ITEM_HANDLER_INVISIBILITY = 13,
    ITEM_HANDLER_SLEEPING_BOMB = 14,
    ITEM_HANDLER_TELEPORT = 15,
    ITEM_HANDLER_ARROW = 16,
    ITEM_HANDLER_EMBEDDED_ARROW = 17,
    ITEM_HANDLER_SPEAR_TRAP = 18,
    ITEM_HANDLER_ACTIVATE_PICKUP = 19,
    ITEM_HANDLER_STATUS_CLOUD = 20,
    ITEM_HANDLER_RESURRECTION = 21,
    ITEM_HANDLER_GUN = 22,
    ITEM_HANDLER_FIRE_BLAST = 23,
    ITEM_HANDLER_PICKUP = 24,
    ITEM_HANDLER_FALLING_PICKUP = 25,
    ITEM_HANDLER_THROWN_PICKUP = 26,
    ITEM_HANDLER_UNLOCK = 27,
    ITEM_HANDLER_NOOP = 28,
    ITEM_HANDLER_COUNT = 29
};

typedef struct ItemNotification {
    short item, ticks;
} ItemNotification;

enum ItemMotionResult {
    ITEM_MOTION_OUT_OF_BOUNDS = -1,
    ITEM_MOTION_AIRBORNE = 0,
    ITEM_MOTION_LANDED = 1
};

/* Water contact is latched; fire arrows reuse the same bit for a terrain
 * detonation, whose ticks state takes precedence on subsequent updates. */
enum ItemObjectFlags {
    ITEM_WATER_CONTACT = 1,
    ITEM_FIRE_ARROW_DETONATED = ITEM_WATER_CONTACT
};

enum {
    GRENADE_BLAST_START = 256,
    GRENADE_BLAST_END = 260
};

/* Indices in the item texture archive; no total archive capacity is implied. */
enum ItemImageSlot {
    ITEM_IMAGE_PLAYER_FRAME = 34,
    ITEM_IMAGE_ENEMY_FRAME = 35,
    ITEM_IMAGE_PROXIMITY = 36,
    ITEM_IMAGE_SUSPICIOUS = 37,
    ITEM_IMAGE_COMBAT = 38,
    ITEM_IMAGE_ALERTED = 39,
    ITEM_IMAGE_PLAYER_FILL = 40,
    ITEM_IMAGE_ENEMY_FILL = 41,
    ITEM_IMAGE_ICON_BASE = 42,
    ITEM_IMAGE_SELECTION = 63,
    ITEM_IMAGE_PAPER = 64,
    ITEM_IMAGE_TRIAL_SCROLL_2 = 74,
    ITEM_IMAGE_TRIAL_SCROLL_1 = 75,
    ITEM_IMAGE_TRIAL_SCROLL_3 = 76,
    ITEM_IMAGE_TRIAL_DOCUMENT = 77
};

/* Shared payload; words retain item-specific roles rather than one universal
 * controller state machine. */
typedef struct ItemObject {
    int ticks;
    unsigned int flags;
    ModelPart part;
    /* pad is gravity in ordinary motion, extra vertical speed in scaled motion. */
    VECTOR velocity;
    SVECTOR model_rotation;
    Actor *owner;
    union {
        Actor *actor;
        ModelInstance *model;
    } target;
    /* Flight speed, target distance, marker index or controller-specific state. */
    int state, floor_height;
    WeaponTrail *trail;
} ItemObject;

typedef struct ItemSlot {
    short item; /* Inventory/model identity. Trial reuses some stock slots. */
    short handler; /* ItemHandler; reloaded by UpdateItems on the next tick. */
    struct ItemSlot *next;
    ItemObject object;
} ItemSlot;

typedef struct MapExplorationLayer {
    /* X/Z anchors and a strict lower Y bound, in world coordinates / 10. */
    short x, y, z;
    /* Map-pixel origin: low byte X, high byte Y. */
    unsigned short origin;
} MapExplorationLayer;

enum MissionItemPlacementEncoding {
    MISSION_ITEM_NO_PLACEMENT = 127,
    MISSION_ITEM_COORDINATE_BIAS = 127,
    MISSION_ITEM_CELL_SIZE = 1000,
    MISSION_ITEM_CELL_CENTER = MISSION_ITEM_CELL_SIZE / 2
};

typedef struct MissionItemPlacement {
    /* Biased unsigned cell coordinates; item is the stock index. */
    unsigned char x, y, z, item;
} MissionItemPlacement;

typedef struct GrappleScreenPoint {
    short x, y;
    int depth;
} GrappleScreenPoint;

/* The grapple uses ItemObject.ticks as this status, not elapsed time. Its
 * state field holds flight speed, becoming zero during the attachment wait. */
enum GrappleStatus {
    GRAPPLE_ABSENT = -1,
    GRAPPLE_PENDING = 0,
    GRAPPLE_PULLING = 1,
    GRAPPLE_RELEASED = 2
};

enum {
    GRAPPLE_FLIGHT_SPEED = 600,
    GRAPPLE_PULL_SPEED = 400,
    GRAPPLE_ATTACH_WAIT = 4,
    GRAPPLE_TRAIL_CAPACITY = 64,
    GRAPPLE_TRAIL_STOP_COUNT = GRAPPLE_TRAIL_CAPACITY - 1
};

extern ItemSlot *ItemStorage, ItemList;
extern ItemSlot *ItemFreeSlots[ITEM_SLOT_COUNT], **ItemFreeCursor;
extern short ItemResetPending;
extern VECTOR *ItemMarkerPositions[ITEM_MARKER_COUNT];
extern CVECTOR ItemMarkerColors[ITEM_MARKER_COUNT];
extern short MissionMapRevealCommand[MISSION_MAP_REVEAL_BUTTON_COUNT + 1];
extern int MissionMapRevealProgress, MissionMapLastDrawTick;
extern ModelInstance *ItemModels[];
extern ModelInstance *ColoredRiceModels[];
extern ModelInstance *HeldItemModel;
extern void (*ItemHandlers[])(ItemSlot *slot);
extern int ItemAimTicks;
extern MapExplorationLayer *MapExplorationLayers[];
extern MapExplorationLayer MapExplorationLayerData[31];
extern short MapExplorationScales[];
extern unsigned char *MapExplorationBits;
extern int MissionMapRevealed;
extern GsIMAGE ItemImage;
extern char ItemTextureArchivePath[], MissionMapImageFormat[], MissionMapImageDirectory[];
extern char ItemShurikenModelPath[], ItemGrappleModelPath[], ItemArrowModelPath[];
extern char ItemCaltropsModelPath[], ItemSpearModelPath[], ItemKunaiModelPath[];
extern char ItemGunModelPath[], ItemRiceModel1Path[], ItemRiceModel2Path[];
extern char ItemRiceModel3Path[], ItemRiceModel4Path[], ItemRiceModel5Path[];
extern char ItemMineModelPath[], ItemSmokeBombModelPath[], ItemGrenadeModelPath[];
extern char ItemHealingPotionModelPath[], ItemAntidoteModelPath[];
extern char ItemSleepingBombModelPath[], ItemTeleportModelPath[], ItemPoisonedRiceModelPath[];
extern char ItemBoxModelPath[], ItemHealingRiceModelPath[];

GsIMAGE *PrepareItemImage(unsigned long *data);
void InitMissionItems(void);
void FreeMissionItems(void);
void ResetItems(void);
ItemSlot *AllocateItem(void);
void RegisterItem(ItemSlot *slot);
void RemoveItem(ItemSlot *slot);
void ControlNoopItem(ItemSlot *slot);
int UpdateItemMotion(ItemObject *object);
int UpdateItemScaledMotion(ItemObject *object);
int DrawItem(ItemSlot *slot);
int DrawItemYXZ(ItemSlot *slot);
void ControlThrownPickup(ItemSlot *slot);
void ControlItemPickup(ItemSlot *slot);
void ControlFallingPickup(ItemSlot *slot);
void RefreshActorItemSelection(Actor *actor);
short CountActorItems(Actor *actor, short *kinds, int *quantity);
unsigned char FindActorItem(Actor *actor, unsigned char current, int count, int previous);
extern GsSPRITE ItemIcons[];
extern short ItemSelectionRow;
ItemObject *PlaceItemPickup(VECTOR *position, int item);
ItemObject *DropHeldActorItem(Actor *actor, VECTOR *position, int item);
ItemObject *PlaceActorHealingRice(Actor *actor);
void ActivateItemPickup(ItemSlot *slot);

extern ItemNotification ItemNotifications[ITEM_NOTIFICATION_COUNT];
extern VECTOR ItemAim;
extern VECTOR ItemAimTracePosition;
extern VECTOR GrappleAimTracePosition;
extern VECTOR ItemAimPosition;
VECTOR *TraceItemAim(VECTOR *position, SVECTOR *direction, short count);
VECTOR *TraceGrappleAim(VECTOR *position, VECTOR *attachment, SVECTOR *direction, short count);
void PlaceMissionItemUnlocks(void);
extern MissionItemPlacement MissionItemPlacements[];
extern unsigned char MissionItemIndices[][3];
ItemObject *PlaceItemUnlock(VECTOR *position, short item);
void ControlItemUnlock(ItemSlot *slot);
void UpdateItems(void);

int NotifyItemPickup(int item);
int ConsumeActorItem(Actor *actor);
int RefundActorItem(Actor *actor);
void ControlCurrentActorItem(void);
void ShowHeldActorItem(int item);
void HideHeldActorItem(void);
void *ThrowActorShuriken(Actor *actor, VECTOR *direction);
void *ThrowActorKunai(Actor *actor, VECTOR *direction);
void ControlShuriken(ItemSlot *slot);
void ControlKunai(ItemSlot *slot);
void *SpawnArrow(VECTOR *position, VECTOR *direction);
ItemObject *SpawnPoisonArrow(VECTOR *position, VECTOR *direction);
ItemObject *SpawnNonWeaponArrow(VECTOR *position, VECTOR *direction);
void ControlArrow(ItemSlot *slot);
void ControlEmbeddedArrow(ItemSlot *slot);
void *SpawnSpearTrap(VECTOR *position, VECTOR *direction);
ItemObject *SpawnPoisonSpearTrap(VECTOR *position, VECTOR *direction);
void ControlSpearTrap(ItemSlot *slot);
void *FireActorGun(Actor *actor, Actor *target, VECTOR *direction);
void ControlGun(ItemSlot *slot);
void *LaunchActorGrapple(Actor *actor, VECTOR *direction);
int GetGrappleStatus(void);
int ReleaseGrapple(void);
VECTOR *GetGrapplePosition(void);
extern ItemObject *ActiveGrapple;
extern int GrapplePointCount, GrappleTicks;
extern VECTOR GrapplePosition;
extern VECTOR GrapplePullDirection;
extern GrappleScreenPoint GrapplePoints[];
void ControlGrapple(ItemSlot *slot);
void DrawGrappleRope(ItemObject *object);
int UpdateGrappleTrail(GrappleScreenPoint *point);
int UseActorHealingPotion(Actor *actor);
int UseActorAntidote(Actor *actor);
int UseActorHealingRice(Actor *actor);
int RestoreActorBreath(Actor *actor);
void *PlaceActorMine(Actor *actor);
void ControlMine(ItemSlot *slot);
void *PlaceActorColoredRice(Actor *actor);
void ControlColoredRice(ItemSlot *slot);
void *FireActorPoisonDart(Actor *actor, VECTOR *direction);
void ControlPoisonDart(ItemSlot *slot);
void *FireActorFireArrow(Actor *actor, VECTOR *direction);
void ControlFireArrow(ItemSlot *slot);
void *UseActorInvisibility(Actor *actor);
void ControlInvisibility(ItemSlot *slot);
void *UseActorConfusionPowder(Actor *actor);
void ControlConfusionPowder(ItemSlot *slot);
void *UseActorTeleport(Actor *actor);
Actor *FindTeleportTarget(Actor *owner, int range);
void ControlTeleport(ItemSlot *slot);
void *UseActorFireBreath(Actor *actor);
void ControlFireBreath(ItemSlot *slot);
void *SpawnFireBlast(Actor *owner, VECTOR *position);
void ControlFireBlast(ItemSlot *slot);
ItemObject *SpawnSpitProjectile(VECTOR *position, VECTOR *direction);
ItemObject *SpawnSmokeTrap(VECTOR *position, VECTOR *direction);
ItemObject *SpawnPoisonCloud(VECTOR *position, VECTOR *direction);
void ControlStatusCloud(ItemSlot *slot);
void ControlResurrection(ItemSlot *slot);
extern VECTOR ResurrectionPosition;
extern unsigned int ResurrectionVoiceTicks;
extern int ResurrectionReturnTicks;
void *SpawnActorCaltrops(Actor *actor);
void ControlCaltrops(ItemSlot *slot);
void *ThrowActorGrenade(Actor *actor, VECTOR *direction);
void ControlGrenade(ItemSlot *slot);
void *ThrowActorSmokeBomb(Actor *actor);
void ControlSmokeBomb(ItemSlot *slot);
void *ThrowActorPoisonedRice(Actor *actor);
Actor *FindRiceTarget(Actor *owner, VECTOR *position);
void ControlPoisonedRice(ItemSlot *slot);
void *ThrowActorSleepingBomb(Actor *actor, VECTOR *direction);
void ControlSleepingBomb(ItemSlot *slot);

#endif
