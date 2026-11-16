#include "model.h"
#include "memory.h"

void FreeOwnedModelPair(ModelInstance *models)
{
    if (models) {
        vfree(models[0].header->faces);
        vfree(models[0].header->parts[0].vertices);
        vfree(models[0].header);
        vfree(models[1].header->faces);
        vfree(models[1].header->parts[0].vertices);
        vfree(models[1].header);
        vfree(models);
    }
}
