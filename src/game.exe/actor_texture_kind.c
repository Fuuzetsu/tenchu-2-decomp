#include "actor.h"

short UsesRelocatedActorTextures(short kind)
{
    switch (kind)
    {
    case ACTOR_KIND_RIKIMARU:
    case ACTOR_KIND_AYAME:
    case ACTOR_KIND_TATSUMARU:
    case 0x80:
    case 0x81:
    case 0x82:
    case 0xf8:
    case 0xf9:
        return 0;
    default:
        return 1;
    }
}
