#include "model_draw.h"

int DrawModelInstance(ModelInstance *model)
{
    MATRIX matrix;
    ModelPartHeader *parts = model->header->parts;
    int result = 1;
    int index;

    ModelVertexBuffer = model->header->vertex_count < MODEL_SCRATCHPAD_VERTEX_THRESHOLD
        ? (ProjectedVertex *)0x1f800000 : ModelVertexStorage;
    switch (ModelDrawMode & MODEL_DRAW_MODE_MASK)
    {
    case MODEL_DRAW_TEXTURED:
    case MODEL_DRAW_FADED:
    case MODEL_DRAW_WIREFRAME:
        if (!(ModelDrawMode & MODEL_DRAW_SKIP_OBJECT_CHECKS))
        {
            result = ProjectModelPoint(&model->parts[0].coord, 0);
            if (result < 0)
                return -1;
            index = GsGetWorkBase() - DrawPackets[0] - DrawingPage * DRAW_BUFFER_BYTES;
            /* Retail budgets one GT4 per pair of faces, not worst-case output. */
            if ((unsigned int)index >= (unsigned int)DRAW_BUFFER_BYTES -
                    (model->header->face_count / 2) * sizeof(POLY_GT4))
                return -1;
        }
        for (index = 0; index < model->header->part_count; index++)
        {
            GsGetLs(&model->parts[index].coord, &matrix);
            GsSetLsMatrix(&matrix);
            ProjectModelVertices(&parts[index]);
        }
        CurrentModelColors = ModelColorTables[MODEL_COLOR_OBJECTS];
        break;

    case MODEL_DRAW_TERRAIN_BLEND:
    case MODEL_DRAW_TERRAIN_OPAQUE:
    case MODEL_DRAW_SKY:
    case MODEL_DRAW_BACKDROP:
        CurrentModelColors = ModelColorTables[MODEL_COLOR_WORLD];
        GsGetLs(&model->parts[0].coord, &matrix);
        if (ModelDrawMode == MODEL_DRAW_BACKDROP)
        {
            ProjectModelVerticesSoftware(parts, &matrix);
            ModelOrderingBias = -1;
            DrawModelFaces(model->header);
            ModelOrderingBias = 0;
            return 0;
        }
        GsSetLsMatrix(&matrix);
        if (ModelDrawMode == MODEL_DRAW_SKY)
            ProjectModelVertices(parts);
        else
            ProjectModelVerticesClamped(parts);
        break;
    }
    DrawModelFaces(model->header);
    return result;
}
