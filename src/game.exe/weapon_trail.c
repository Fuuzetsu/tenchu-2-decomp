#include "effect.h"
#include "geometry.h"

WeaponTrail *CreateWeaponTrail(void)
{
    Effect *effect = AllocateEffect();
    WeaponTrail *trail = (WeaponTrail *)effect->data;

    effect->kind = EFFECT_KIND_WEAPON_TRAIL;
    effect->handler = EFFECT_HANDLER_WEAPON_TRAIL;
    RegisterEffect(effect);
    trail->interval = 4;
    return trail;
}

void UpdateWeaponTrail(WeaponTrail *trail, TrailPoint *point)
{
    if (!point)
    {
        trail->interval = 0;
        return;
    }
    trail->points[trail->next] = *point;
    trail->next = (trail->next + 1) & (WEAPON_TRAIL_POINT_COUNT - 1);
    if (trail->count < WEAPON_TRAIL_POINT_COUNT - 1)
        trail->count++;
    else
        trail->oldest = (trail->oldest + 1) & (WEAPON_TRAIL_POINT_COUNT - 1);
}

void DrawWeaponTrail(Effect *effect)
{
    WeaponTrail *trail = (WeaponTrail *)effect->data;
    int blue, red;
    short index, next;
    TrailPoint *first, *second;
    int dx, dy;

    blue = (unsigned char)ClampInt(0, 255, 96 - trail->count * 16);
    red = (unsigned char)ClampInt(0, 255, blue - 16);
    if (trail->age++ >= trail->interval)
    {
        if (trail->oldest == trail->next)
        {
            if (trail->interval == 0)
                trail->finished = 1;
        }
        else
            trail->oldest = (trail->oldest + 1) & (WEAPON_TRAIL_POINT_COUNT - 1);
        if (trail->count > 0)
            trail->count--;
        trail->age = 0;
    }
    if (trail->count >= 2)
    {
        for (index = (trail->oldest + 1) & (WEAPON_TRAIL_POINT_COUNT - 1);
             ((index + 1) & (WEAPON_TRAIL_POINT_COUNT - 1)) != trail->next; index = next)
        {
            first = &trail->points[index];
            next = (index + 1) & (WEAPON_TRAIL_POINT_COUNT - 1);
            second = &trail->points[next];
            WeaponTrailQuad.x0 = first->x0;
            WeaponTrailQuad.y0 = first->y0;
            WeaponTrailQuad.x1 = first->x1;
            WeaponTrailQuad.y1 = first->y1;
            setRGB0(&WeaponTrailQuad, red, red, blue);
            setRGB1(&WeaponTrailQuad, red, red, blue);
            dx = (second->x0 - second->x1) >> 8;
            second->x0 -= dx;
            second->x1 += dx;
            dy = (second->y0 - second->y1) >> 8;
            second->y0 -= dy;
            second->y1 += dy;
            WeaponTrailQuad.x2 = second->x0;
            WeaponTrailQuad.y2 = second->y0;
            WeaponTrailQuad.x3 = second->x1;
            WeaponTrailQuad.y3 = second->y1;
            blue = (unsigned char)ClampInt(0, 255, blue + 16);
            red = (unsigned char)ClampInt(0, 255, blue - 8);
            setRGB2(&WeaponTrailQuad, red, red, blue);
            setRGB3(&WeaponTrailQuad, red, red, blue);
            DrawTexturedQuad(&WeaponTrailQuad, first->depth, 1);
        }
    }
    if (trail->finished)
        RemoveEffect(effect);
}
