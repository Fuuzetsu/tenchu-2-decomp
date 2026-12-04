#ifndef TENCHU2_EFFECT_H
#define TENCHU2_EFFECT_H

#include "graphics.h"
#include "geometry.h"

enum SmokeKind {
    SMOKE_DUST, SMOKE_LARGE, SMOKE_FAST, SMOKE_PUFF, SMOKE_LONG_PUFF
};

enum BloodContact {
    BLOOD_AIR, BLOOD_WALL, BLOOD_GROUND, BLOOD_WATER, BLOOD_SUBMERGED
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
    short age[8], lifetime, gravity, spin, unknownD2;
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
    ScreenPoint points[48];
    unsigned char color[3], pad;
    SVECTOR color_step;
    short blend, finished, count;
} LineTrail;

typedef struct ProjectedQuadEffect {
    VECTOR *points[4];
    unsigned char unknown10[68];
    POLY_GT4 quad;
    struct GsCOORDINATE2 *parent;
    short blend;
} ProjectedQuadEffect;

typedef struct WeaponTrail {
    /* The same ribbon payload is used for projectile and transformation trails. */
    TrailPoint points[16];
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
extern GsSPRITE FlameSprites[5];
extern GsSPRITE DustSprite, SmokeSprite, SmallSmokeSprite, SmokePuffSprite;
extern GsSPRITE BubbleSprite, HealingSprite;
extern GsSPRITE ExplosionSprites[6], EmberSprite;
extern POLY_FT4 LeavesQuad, WindDebrisQuad;
extern POLY_FT4 PaperQuad;
extern GsSPRITE ScreenOverlaySprite;
extern Effect *EffectStorage, EffectList;
extern Effect *EffectFreeSlots[EFFECT_SLOT_COUNT];
extern Effect **EffectFreeCursor;
extern char EffectArchivePath[];
extern short WeatherEnabled;
extern int BloodPhase;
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
