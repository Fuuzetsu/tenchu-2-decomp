#include "mission_scenario.h"
#include "graphics.h"

void DrawEquipmentDescription(short x, short y)
{
    if (EquipmentDescriptionQuad.u0 || EquipmentDescriptionQuad.u1) {
        EquipmentDescriptionQuad.x0 = EquipmentDescriptionQuad.x2 = x;
        EquipmentDescriptionQuad.y0 = EquipmentDescriptionQuad.y1 = y;
        EquipmentDescriptionQuad.y2 = EquipmentDescriptionQuad.y3 =
            y + EQUIPMENT_DESCRIPTION_GLYPH_ROWS;
        EquipmentDescriptionQuad.x1 = EquipmentDescriptionQuad.x3 =
            x + (EquipmentDescriptionQuad.u1 - EquipmentDescriptionQuad.u0);
        GsSortPoly(&EquipmentDescriptionQuad, CurrentOrderingTable, 1);
    }
}
