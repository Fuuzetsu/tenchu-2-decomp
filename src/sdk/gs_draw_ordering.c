#include "sdk_graphics.h"

void GsDrawOt(GsOT *table)
{
    DrawOTag((unsigned long *)table->tag);
}
