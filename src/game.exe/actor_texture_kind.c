#include "actor.h"

short UsesRelocatedActorTextures(short kind)
{
    switch (kind)
    {
    case 0:
    case 1:
    case 2:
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
