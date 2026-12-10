#ifndef TENCHU2_EFFECT_H
#define TENCHU2_EFFECT_H

#include "graphics.h"
#include "geometry.h"

enum SmokeKind {
    SMOKE_DUST, SMOKE_LARGE, SMOKE_FAST, SMOKE_PUFF, SMOKE_LONG_PUFF
};

enum ExplosionKind {
    EXPLOSION_LARGE, EXPLOSION_SMALL, EXPLOSION_SMALL_SILENT
};

enum MovementTrailKind {
    MOVEMENT_TRAIL_DUST, MOVEMENT_TRAIL_SPLASH, MOVEMENT_TRAIL_BUBBLES
};

enum DispersingSmokeKind {
    DISPERSING_SMOKE_RED, DISPERSING_SMOKE_GREEN,
    DISPERSING_SMOKE_GRAY, DISPERSING_SMOKE_PUFF
};

enum HealingEffectKind {
    HEALING_EFFECT_HEALTH, HEALING_EFFECT_ANTIDOTE, HEALING_EFFECT_BREATH
};

enum PaperEffectKind {
    PAPER_EFFECT_OUTWARD, PAPER_EFFECT_RISING,
    PAPER_EFFECT_BURST, PAPER_EFFECT_SCATTERED
};

enum HitSparkKind {
    HIT_SPARK_IMPACT, HIT_SPARK_WEAPON
};

/* Weapon trails reserve one ring slot; line trails stop advancing their count
 * before the last slot, but continue overwriting that slot on later updates. */
enum {
    WEAPON_TRAIL_POINT_COUNT = 16,
    LINE_TRAIL_POINT_COUNT = 48
};

enum BloodContact {
    BLOOD_AIR, BLOOD_WALL, BLOOD_GROUND, BLOOD_WATER, BLOOD_SUBMERGED
};

/* Indices in the shared effect image archive, established by its consumers. */
enum EffectImage {
    EFFECT_IMAGE_WEAPON_TRAIL = 0,
    EFFECT_IMAGE_BLOOD_DROP = 1,
    EFFECT_IMAGE_SURFACE_BLOOD = 2,
    EFFECT_IMAGE_WALL_BLOOD = 3,
    EFFECT_IMAGE_BLOOD_POOL = 4,
    EFFECT_IMAGE_BLOOD_MASK = 5,
    EFFECT_IMAGE_EXPLOSION_0 = 6,
    EFFECT_IMAGE_EXPLOSION_1 = 7,
    EFFECT_IMAGE_EXPLOSION_2 = 8,
    EFFECT_IMAGE_EXPLOSION_3 = 9,
    EFFECT_IMAGE_EXPLOSION_4 = 10,
    EFFECT_IMAGE_FLAME_0 = 12,
    EFFECT_IMAGE_FLAME_1 = 13,
    EFFECT_IMAGE_FLAME_2 = 14,
    EFFECT_IMAGE_FLAME_3 = 15,
    EFFECT_IMAGE_HIT_SPARK = 16,
    EFFECT_IMAGE_WATER_RIPPLE = 17,
    EFFECT_IMAGE_WEAPON_SPARK = 18,
    EFFECT_IMAGE_DUST = 19,
    EFFECT_IMAGE_UNKNOWN_20 = 20,
    EFFECT_IMAGE_HEALING = 21,
    EFFECT_IMAGE_SMOKE = 22,
    EFFECT_IMAGE_SMALL_SMOKE = 23,
    EFFECT_IMAGE_EMBER = 24,
    EFFECT_IMAGE_SMOKE_PUFF = 25,
    EFFECT_IMAGE_WIND_DEBRIS = 26,
    EFFECT_IMAGE_HUD_DIGIT = 27,
    EFFECT_IMAGE_ACTOR_SHADOW = 28,
    EFFECT_IMAGE_WATER_SPLASH = 29,
    EFFECT_IMAGE_SCREEN_OVERLAY = 30,
    EFFECT_IMAGE_SNOW = 32,
    EFFECT_IMAGE_RAIN_SPLASH = 33,
    EFFECT_IMAGE_BUBBLE = 34,
    EFFECT_IMAGE_LEAVES = 35
};

enum {
    EFFECT_EXPLOSION_FRAME_COUNT = 5,
    EFFECT_EXPLOSION_SMOKE_FRAME = EFFECT_EXPLOSION_FRAME_COUNT,
    EFFECT_EXPLOSION_SPRITE_COUNT = EFFECT_EXPLOSION_FRAME_COUNT + 1
};

/* Reset initializes every slot; allocation starts reclaiming with two left. */
enum {
    EFFECT_SLOT_COUNT = 64,
    EFFECT_RECLAIM_AT = EFFECT_SLOT_COUNT - 2
};

/* Kinds below POINT survive pool reclamation. This is a category, not list
 * ordering: RegisterEffect appends every kind to the same list. */
enum EffectKind {
    EFFECT_KIND_WEAPON_TRAIL = 0,
    EFFECT_KIND_TEXTURE_ANIMATION,
    EFFECT_KIND_TEXTURE_SCROLL,
    EFFECT_KIND_LINE_TRAIL,
    EFFECT_KIND_POINT,
    EFFECT_KIND_RECTANGLE,
    EFFECT_KIND_SPRITE,
    EFFECT_KIND_PROJECTED_QUAD,
    EFFECT_KIND_BLOOD,
    EFFECT_KIND_BLOOD_POOL,
    EFFECT_KIND_FRAGMENT,
    EFFECT_KIND_QUAD,
    EFFECT_KIND_WATER_RIPPLE,
    EFFECT_KIND_FIRST_RECLAIMABLE = EFFECT_KIND_POINT
};

/* Indices into EffectDrawFunctions. A scrolling texture keeps its kind while
 * changing from the initial VRAM copy to the scrolling handler. */
enum EffectHandler {
    EFFECT_HANDLER_UNASSIGNED = -1,
    EFFECT_HANDLER_WEAPON_TRAIL,
    EFFECT_HANDLER_POINT,
    EFFECT_HANDLER_RECTANGLE,
    EFFECT_HANDLER_LINE_TRAIL,
    EFFECT_HANDLER_TEXTURE_ANIMATION,
    EFFECT_HANDLER_TEXTURE_SCROLL_INIT,
    EFFECT_HANDLER_TEXTURE_SCROLL,
    EFFECT_HANDLER_SPRITE,
    EFFECT_HANDLER_PROJECTED_QUAD,
    EFFECT_HANDLER_BLOOD,
    EFFECT_HANDLER_BLOOD_POOL,
    EFFECT_HANDLER_FRAGMENT,
    EFFECT_HANDLER_QUAD,
    EFFECT_HANDLER_WATER_RIPPLE,
    EFFECT_HANDLER_EMPTY,
    EFFECT_HANDLER_COUNT
};

typedef struct Effect {
    int kind, handler;
    struct Effect *next;
    unsigned char data[236];
} Effect;

struct GsCOORDINATE2;

typedef struct EffectPosition {
    int vx, vy, vz;
} EffectPosition;

typedef struct SpriteEffect {
    EffectPosition position;
    struct { short vx, vy, vz; } velocity;
    short count;
    unsigned char color[3], pad;
    SVECTOR color_step;
    short size[2][2];
    int frame_count;
    GsSPRITE *frames[8];
    union { short durations[8], dust_sizes[8]; } parameters;
    short clocks[8], frame[8];
    SVECTOR offsets[8];
    short age[8], lifetime, gravity, spin;
    int depth_offset;
    struct GsCOORDINATE2 *parent;
    void (*motion)(void *payload);
} SpriteEffect;

typedef struct PointEffect {
    VECTOR position;
    SVECTOR points[12], velocity[12];
    unsigned char color[3], pad;
    SVECTOR color_step;
    short age, lifetime, gravity, blend;
    struct GsCOORDINATE2 *parent;
    short width, height;
} PointEffect;

typedef struct QuadEffect {
    VECTOR position;
    struct { short vx, vy, vz, radius; } offsets[8];
    struct { short vx, vy, vz; } rotation[8], velocity[8];
    SVECTOR corners[4];
    POLY_FT4 *quad;
    struct GsCOORDINATE2 *parent;
    short blend, count;
    int age, lifetime;
    void (*motion)(void *payload);
} QuadEffect;

/* Blood drops, blood pools and ripples share this surface-particle layout. */
typedef struct SurfaceEffect {
    /* Blood drops retain the last floor height in position[i].pad. */
    VECTOR position[4];
    SVECTOR velocity[4];
    unsigned char contact[4];
    union { int radius[4], speed; } radial;
    short width[4], depth[4], rise_x[4], rise_z[4];
    struct GsCOORDINATE2 *parent;
    short age[4], slide[4], lifetime, gravity;
} SurfaceEffect;

typedef struct TrailPoint {
    short x0, y0, x1, y1;
    int depth;
} TrailPoint;

typedef struct ScreenPoint {
    short x, y;
} ScreenPoint;

typedef struct LineTrail {
    ScreenPoint points[LINE_TRAIL_POINT_COUNT];
    unsigned char color[3], pad;
    SVECTOR color_step;
    short blend, finished, count;
} LineTrail;

typedef struct ProjectedQuadEffect {
    VECTOR *points[4];
    /* AllocateEffect clears this span; the projected-quad code leaves it alone. */
    unsigned char unknown10[68];
    POLY_GT4 quad;
    struct GsCOORDINATE2 *parent;
    short blend;
} ProjectedQuadEffect;

typedef struct WeaponTrail {
    /* The same ribbon payload is used for projectile and transformation trails. */
    TrailPoint points[WEAPON_TRAIL_POINT_COUNT];
    short age, interval, oldest, next, finished, count;
} WeaponTrail;

extern POLY_GT4 WeaponTrailQuad;
extern POLY_GT4 ActorShadowQuad;
extern POLY_FT4 WaterRippleQuad;
extern POLY_FT4 BloodPoolQuad;
extern unsigned short BloodMaskClut;
extern GsSPRITE BloodDropSprite;
extern GsSPRITE SubmergedBloodSprite;
extern POLY_FT4 WallBloodQuad;
extern POLY_FT4 SurfaceBloodQuad;
extern short BloodMaskX, BloodMaskY;
extern GsSPRITE WaterSplashSprite, HitSparkSprite, WeaponSparkSprite;
extern GsSPRITE ExtraHitSparkSprite, EffectSprite20;
extern GsSPRITE FlameSprites[5];
extern GsSPRITE DustSprite, SmokeSprite, SmallSmokeSprite, SmokePuffSprite;
extern GsSPRITE BubbleSprite, HealingSprite;
/* Five explosion frames plus the puff sprite. SmokePuffSprite is a linker
 * alias for the final element, shared by smoke and explosion constructors. */
extern GsSPRITE ExplosionSprites[EFFECT_EXPLOSION_SPRITE_COUNT], EmberSprite;
extern POLY_FT4 LeavesQuad, WindDebrisQuad;
extern POLY_FT4 PaperQuad;
extern GsSPRITE ScreenOverlaySprite;
extern Effect *EffectStorage, EffectList;
extern Effect *EffectFreeSlots[EFFECT_SLOT_COUNT];
extern Effect **EffectFreeCursor;
extern char EffectArchivePath[];
extern short EffectImagesPending;
extern short WeatherEnabled;
extern int BloodBurstPhase;
extern void (*WeatherAfterUpdate)(void);
extern void (*EffectDrawFunctions[EFFECT_HANDLER_COUNT])(Effect *);

void ResetEffectSystem(short map);
void InitEffects(short map);
void InitMapEffects(short map);
void UpdateMapEffects(short map);
void ClearMapEffects(short map);
void DrawEffects(void);
void ResetEffects(void);
Effect *AllocateEffect(void);
void RegisterEffect(Effect *effect);
void RemoveEffect(Effect *effect);
PointEffect *CreatePointEffect(void);
PointEffect *CreateRectangleEffect(void);
void InitPointBurst(PointEffect *points, VECTOR *position, SVECTOR *controls, int gravity);
void InitDirectedPointBurst(PointEffect *points, VECTOR *position, SVECTOR *direction, short spread);
void InitRectangleBurst(PointEffect *points, VECTOR *position, SVECTOR *controls, int gravity);
SpriteEffect *CreateSpriteEffect(void);
QuadEffect *CreateQuadEffect(void);
void DrawQuadEffect(Effect *effect);
void UpdateWindQuads(void *payload);
void UpdateOutwardPaper(void *payload);
void UpdateRisingPaper(void *payload);
void UpdateBurstPaper(void *payload);
void UpdateScatteredPaper(void *payload);
SurfaceEffect *CreateWaterRipple(void);
SurfaceEffect *CreateBloodPool(void);
SurfaceEffect *CreateBloodEffect(void);
void DrawBloodEffect(Effect *effect);
void DrawAirborneBlood(SurfaceEffect *blood, int index);
void DrawSubmergedBlood(SurfaceEffect *blood, int index);
void DrawWallBlood(SurfaceEffect *blood, int index);
void DrawGroundBlood(SurfaceEffect *blood, int index);
void DrawWaterBlood(SurfaceEffect *blood, int index);
void DrawEmberSpriteEffect(void *payload);
void DrawSmokeSpriteEffect(void *payload);
void DrawDustSpriteEffect(void *payload);
void DrawHealingSpriteEffect(void *payload);
void DrawSleepGasSpriteEffect(void *payload);
void DrawDispersingSpriteEffect(void *payload);
void DrawSpriteEffect(Effect *effect);
void DrawPointEffect(Effect *effect);
void DrawRectangleEffect(Effect *effect);
void DrawWaterRipple(Effect *effect);
void DrawBloodPool(Effect *effect);
void DrawWorldLine(VECTOR *start, VECTOR *end, unsigned int color);
void SetEffectTransform(VECTOR *position, struct GsCOORDINATE2 *parent);
void SetRotatedEffectTransform(VECTOR *position, SVECTOR *rotation,
                               struct GsCOORDINATE2 *parent);
WeaponTrail *CreateWeaponTrail(void);
void UpdateWeaponTrail(WeaponTrail *trail, TrailPoint *point);
void DrawWeaponTrail(Effect *effect);
LineTrail *CreateLineTrail(void);
short UpdateLineTrail(LineTrail *trail, ScreenPoint *point);
void DrawLineTrail(Effect *effect);
ProjectedQuadEffect *CreateProjectedQuadEffect(void);
void DrawProjectedQuadEffect(Effect *effect);
void DrawFootShadow(VECTOR *feet, short width);
void DrawScreenOverlay(short scale, unsigned int color);
void DrawStorySprite(VECTOR *position, GsSPRITE *sprite);
void DrawScreenBlend(short intensity, int unused, int blend, int depth);
void DrawPatternedScreenBlend(short intensity, short pattern, short blend, int depth);
void SpawnSmoke(VECTOR *position, int kind);
void SpawnMovementTrail(VECTOR *position, SVECTOR *velocity, int kind);
void SpawnExplosion(VECTOR *position, int kind);
void SpawnFuseSparks(VECTOR *position);
void SpawnConfusionPowder(VECTOR *position, int yaw);
void SpawnDispersingSmoke(VECTOR *position, VECTOR *velocity, int kind);
void SpawnSleepGas(VECTOR *position, int first_phase);
void SpawnFlame(VECTOR *position, int size, int lifetime);
void SpawnWaterSplash(VECTOR *position, int size);
void SpawnWaterRipple(VECTOR *position, int speed);
void SpawnWaterSpray(VECTOR *position, int size);
SurfaceEffect *SpawnBloodPool(VECTOR *position);
void SpawnBlood(VECTOR *position, short yaw, int speed, int gravity);
void SpawnHitBlood(VECTOR *position, short yaw);
void SpawnImpactParticles(VECTOR *position, VECTOR *direction);
PointEffect *SpawnDirectionalBlood(VECTOR *position, VECTOR *direction,
                           unsigned int color, short gravity);
void SpawnNarrowImpactParticles(VECTOR *position, VECTOR *direction);
void SpawnLeaves(VECTOR *position, VECTOR *wind, int count, int concentrated);
void SpawnWindDebris(VECTOR *position, VECTOR *wind, int count);
void SpawnAmbientWaterRipple(void);
void SpawnAmbientImpact(void);

#endif
