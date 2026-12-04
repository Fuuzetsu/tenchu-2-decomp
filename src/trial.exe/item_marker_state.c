#include "item.h"

/* Rice placement and resurrection use the first five slots. ResetItems also
 * clears the sixth slot retained from the campaign map's player marker. */
VECTOR *ItemMarkerPositions[6] = {0, 0, 0, 0, 0, 0};
