#include "model_draw.h"

int DrawModelInstance(ModelInstance *model)
{
    MATRIX matrix;
    ModelPartHeader *parts = model->header->parts;
    int result = 1;
    int index;

    ModelVertexBuffer = model->header->vertex_count < 126
        ? (ProjectedVertex *)0x1f800000 : ModelVertexStorage;
    switch (ModelDrawMode & 15)
    {
    case 0:
    case 1:
    case 6:
        if (!(ModelDrawMode & 0x8000))
        {
            result = ProjectModelPoint(&model->parts[0].coord, 0);
            if (result < 0)
                return -1;
            index = GsGetWorkBase() - DrawPackets[0] - DrawingPage * DRAW_BUFFER_BYTES;
            if ((unsigned int)index >= (unsigned int)DRAW_BUFFER_BYTES - (model->header->face_count / 2) * 52)
                return -1;
        }
        for (index = 0; index < model->header->part_count; index++)
        {
            GsGetLs(&model->parts[index].coord, &matrix);
            GsSetLsMatrix(&matrix);
            ProjectModelVertices(&parts[index]);
        }
        CurrentModelColors = ModelColorTables[0];
        break;

    case 2:
    case 3:
    case 4:
    case 5:
        CurrentModelColors = ModelColorTables[1];
        GsGetLs(&model->parts[0].coord, &matrix);
        if (ModelDrawMode == 5)
        {
            ProjectModelVerticesSoftware(parts, &matrix);
            ModelOrderingBias = -1;
            DrawModelFaces(model->header);
            ModelOrderingBias = 0;
            return 0;
        }
        GsSetLsMatrix(&matrix);
        if (ModelDrawMode == 4)
            ProjectModelVertices(parts);
        else
            ProjectModelVerticesClamped(parts);
        break;
    }
    DrawModelFaces(model->header);
    return result;
}
