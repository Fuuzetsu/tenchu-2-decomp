#include "sdk_graphics.h"

void GsClearOt(unsigned short offset, unsigned short point, GsOT *table)
{
    table->offset = offset;
    table->point = point;
    table->tag = table->org + (1 << table->length) - 1;
    ClearOTagR((unsigned long *)table->org, 1 << table->length);
}
