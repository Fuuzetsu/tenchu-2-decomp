#include "model_draw.h"

/* The shared 8192-byte interval holds 1024 projected vertices. The projection
 * routines retain their unchecked model indices; this declaration adds no guard. */
ProjectedVertex ModelVertexStorage[MODEL_VERTEX_STORAGE_COUNT];
