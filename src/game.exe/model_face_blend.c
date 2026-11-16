#include "model.h"

void SetModelFaceBlendMode3(ModelInstance *model, short enabled)
{
    short i;

    for (i = 0; i < model->header->face_count; i++) {
        if (enabled)
            model->header->faces[i].texture_page |= 0x60;
        else
            model->header->faces[i].texture_page &= ~0x60;
    }
}
