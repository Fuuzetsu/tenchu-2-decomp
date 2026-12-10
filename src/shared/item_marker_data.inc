/* Five colored-rice markers followed by the campaign map's player position.
 * TRIAL retains all six positions and the same colors without drawing that map. */
VECTOR *ItemMarkerPositions[ITEM_MARKER_COUNT] = {0, 0, 0, 0, 0, 0};

CVECTOR ItemMarkerColors[ITEM_MARKER_COUNT] = {
    {255, 0, 0, 0},
    {0, 0, 255, 0},
    {255, 255, 0, 0},
    {127, 0, 127, 0},
    {64, 64, 64, 0},
    {0, 128, 0, 0}
};
