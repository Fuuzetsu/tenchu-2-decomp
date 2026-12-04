#include "actor.h"
#include "effect.h"
#include "map_object.h"
#include "model_draw.h"

void *memset(void *destination, int value, unsigned int size);

void DrawMapObjectFlame(VECTOR *position, int kind, int scale, short *phase)
{
    GsSPRITE sprite;
    ModelPart part;
    int depth, collision, previous;

    memset(&part, 0, sizeof(part));
    sprite = FlameSprites[4];
    part.coord.coord.t[0] = position->vx;
    part.coord.coord.t[2] = position->vz;
    if (scale < 1024)
        part.coord.coord.t[1] = position->vy + 30;
    else if (scale == 1024)
        part.coord.coord.t[1] = position->vy;
    else if (scale <= 1280) {
        part.coord.coord.t[1] = position->vy + 100;
        if (!(kind & 0x8000))
            part.coord.coord.t[0] += 50;
    } else if (scale < 2048)
        part.coord.coord.t[1] = position->vy;
    else
        part.coord.coord.t[1] = position->vy - sprite.h * scale / 256;
    UpdateModelPart(&part);
    depth = ProjectModelPoint(&part.coord, (long *)&sprite.x);
    if (depth > 0) {
        sprite.scaley = sprite.scalex = scale * 3600 / (depth * 4);
        if (sprite.scalex < 0)
            sprite.scalex = 32767;
        if (sprite.scaley < 0)
            sprite.scaley = 32767;
        DrawSprite(&sprite, depth);
    }
    *phase = (*phase + 1) & ~128;
    if (!(kind & 0x7fff)) {
        if (PreviousMapFlameCollision == (*phase >> 8))
            *phase = 0;
        else if ((*phase & 127) > 45 && (previous = MapFlameContact.rotation.pad) == -1) {
            setVector((VECTOR *)MapFlameContact.coord.coord.t,
                      position->vx, position->vy, position->vz);
            setVector(&MapFlameContact.rotation, 0, 0, 0);
            MapFlameContact.coord.flg = 0;
            UpdateModelPart(&MapFlameContact);
            MapFlameContact.rotation.pad = previous;
            collision = SetModelPartCollision(&MapFlameContact, 1);
            if (scale != 4096)
                setVector(&ActorCollisions[collision].size, 150, 100, 150);
            else
                setVector(&ActorCollisions[collision].size, 500, 300, 500);
            ActorCollisions[collision].owner = 0;
            ActorCollisions[collision].offset.flags =
                COLLISION_WEAPON | COLLISION_OBJECT | COLLISION_PAIRED_IMPACT | 0x21;
            *phase = (*phase & 127) | (MapFlameContact.rotation.pad << 8);
        }
    }
}
