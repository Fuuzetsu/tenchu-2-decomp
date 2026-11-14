#include "model.h"
#include "memory.h"

void FreeModelInstance(ModelInstance *model)
{
    vfree(model);
}
