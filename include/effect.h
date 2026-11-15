#ifndef TENCHU2_EFFECT_H
#define TENCHU2_EFFECT_H

#include "graphics.h"
#include "geometry.h"

typedef struct Effect {
    int priority, handler;
    struct Effect *next;
    unsigned char data[236];
} Effect;

struct GsCOORDINATE2;

typedef struct PointEffect {
    VECTOR position;
    SVECTOR points[12], velocity[12];
    unsigned char color[3], pad;
    SVECTOR color_step;
    short age, lifetime, gravity, blend;
    struct GsCOORDINATE2 *parent;
    short width, height;
} PointEffect;

/* Blood drops, blood pools and ripples share this surface-particle layout. */
typedef struct SurfaceEffect {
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

typedef struct WeaponTrail {
    /* The same ribbon payload is used for projectile and transformation trails. */
    TrailPoint points[16];
    short age, interval, oldest, next, finished, count;
} WeaponTrail;

extern POLY_GT4 WeaponTrailQuad;
extern Effect *EffectStorage, EffectList;
extern Effect *EffectFreeSlots[64];
extern Effect **EffectFreeCursor;
extern short WeatherEnabled;
extern void (*WeatherAfterUpdate)(void);

void ResetEffects(void);
Effect *AllocateEffect(void);
void RegisterEffect(Effect *effect);
void RemoveEffect(Effect *effect);
PointEffect *CreatePointEffect(void);
SurfaceEffect *CreateWaterRipple(void);
WeaponTrail *CreateWeaponTrail(void);
void UpdateWeaponTrail(WeaponTrail *trail, TrailPoint *point);
void DrawWeaponTrail(Effect *effect);
void DrawScreenBlend(int intensity, int unused, int blend, int depth);
void SpawnWaterSplash(VECTOR *position, int size);
void SpawnWaterRipple(VECTOR *position, int speed);
void SpawnWaterSpray(VECTOR *position, int size);
void SpawnBloodPool(VECTOR *position);

#endif
