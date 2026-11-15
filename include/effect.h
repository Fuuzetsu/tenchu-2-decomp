#ifndef TENCHU2_EFFECT_H
#define TENCHU2_EFFECT_H

#include "graphics.h"
#include "geometry.h"

typedef struct Effect {
    int priority, handler;
    struct Effect *next;
    unsigned char data[236];
} Effect;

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
WeaponTrail *CreateWeaponTrail(void);
void UpdateWeaponTrail(WeaponTrail *trail, TrailPoint *point);
void DrawWeaponTrail(Effect *effect);
void DrawScreenBlend(int intensity, int unused, int blend, int depth);
void SpawnWaterSplash(VECTOR *position, int size);
void SpawnWaterRipple(VECTOR *position, int speed);
void SpawnBloodPool(VECTOR *position);

#endif
