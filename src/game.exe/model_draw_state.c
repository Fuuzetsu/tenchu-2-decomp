#include "model_draw.h"

int ModelColorEffect = 0;
SVECTOR ProjectionOrigin = {0, 0, 0, 0};
ProjectedVertex *ModelVertexBuffer = ModelVertexStorage;
short ModelDrawMode = MODEL_DRAW_TEXTURED;
short ModelOrderingBias = 0;
