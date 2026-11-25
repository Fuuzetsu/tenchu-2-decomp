#include "sdk_background.h"

void GsSortBg(GsBG *background, GsOT *ot, unsigned short priority)
{
    MATRIX matrix;
    GsBackgroundTile tile;
    unsigned long attribute = background->attribute;
    unsigned short columns, cell_width, cell_height, page;
    unsigned short width, height, index;
    int map_width, map_height, start_x, start_y, end_x, end_y;
    int x, y, screen_x, screen_y, crop_x, crop_y, map_index;
    int background_width, background_height, ordering_index;
    unsigned long *cursor;
    GsCELL *cell;
    GsOT_TAG *tag;

    if ((long)attribute < 0)
        return;
    columns = background->map->ncellw;
    if (!columns || !background->map->ncellh)
        return;
    cell_width = background->map->cellw;
    if (!cell_width) cell_width = 256;
    cell_height = background->map->cellh;
    if (!cell_height) cell_height = 256;
    map_width = cell_width * columns;
    map_height = cell_height * background->map->ncellh;
    tile.code = ((attribute >> 29) & 2) | ((attribute >> 6) & 1) | 0x2c;
    tile.r = background->r;
    tile.g = background->g;
    tile.b = background->b;
    page = ((attribute >> 17) & 0x180) | ((attribute >> 23) & 0x60);
    if ((attribute & 0x08000000) ||
        (*(unsigned long *)&background->scalex == 0x10001000 &&
         background->rotate == 0)) {
        tile.transformed = 0;
    } else {
        tile.transformed = 1;
        matrix = GsIDMATRIX;
        gte_rotate_z_matrix(&matrix, background->rotate);
        gte_scale_matrix(&matrix, background->scalex, background->scaley, 4096);
    }
    start_x = background->scrollx % map_width;
    cursor = (unsigned long *)SdkWorkBase;
    background_width = background->w;
    background_height = background->h;
    if (start_x < 0) start_x += map_width;
    start_y = background->scrolly % map_height;
    if (start_y < 0) start_y += map_height;
    y = start_y;
    crop_y = y % cell_height;
    screen_y = background->y;
    height = cell_height - crop_y;
    if (background_height < height) height = background_height;
    end_y = start_y + background_height;
    end_x = start_x + background_width;
    tile.h = height;
    tile.my = -background->my;
    tile.y = screen_y;
    do {
        x = start_x;
        crop_x = x % cell_width;
        screen_x = background->x;
        width = cell_width - crop_x;
        if (background_width < width) width = background_width;
        map_index = (unsigned int)((y % map_height) / cell_height) * columns +
                    (x % map_width) / cell_width;
        index = background->map->index[map_index];
        if (index != 0xffff) {
            cell = &background->map->base[index];
            *cursor = (unsigned long)(cursor + 10);
            ((GsOT_TAG *)cursor)->num = 9;
            tile.tpage = page | (cell->tpage & 0x81f);
            tile.clut = cell->cba;
            tile.x = screen_x;
            tile.u = (cell->flag & 2) ? cell->u : cell->u + crop_x;
            tile.v = (cell->flag & 1) ?
                cell_height + cell->v - height - crop_y : cell->v + crop_y;
            tile.w = width;
            tile.mx = x - start_x - background->mx;
            tile.flag = cell->flag;
            GsBuildBackgroundPacket(cursor + 1, &tile, &matrix);
            cursor += 10;
        }
        /* The test precedes advancing x. Even a clipped first cell can be
         * followed by a zero-width right-edge tile; retain this behavior. */
        while (x < end_x) {
            map_index++;
            if (map_index % columns == 0) map_index -= columns;
            x += width;
            screen_x += width;
            width = end_x - x;
            if (width > cell_width) width = cell_width;
            index = background->map->index[map_index];
            if (index != 0xffff) {
                cell = &background->map->base[index];
                *cursor = (unsigned long)(cursor + 10);
                ((GsOT_TAG *)cursor)->num = 9;
                tile.tpage = page | (cell->tpage & 0x81f);
                tile.clut = cell->cba;
                tile.x = screen_x - x + start_x;
                tile.u = (cell->flag & 2) ?
                    cell_width + cell->u - width : cell->u;
                tile.v = (cell->flag & 1) ?
                    cell_height + cell->v - height - crop_y : cell->v + crop_y;
                tile.w = width;
                tile.mx = x - start_x - background->mx;
                tile.flag = cell->flag;
                GsBuildBackgroundPacket(cursor + 1, &tile, &matrix);
                cursor += 10;
            }
        }
        screen_y += height;
        y += height;
        height = end_y - y;
        if (height > cell_height) height = cell_height;
        tile.h = height;
        tile.y = screen_y - y + start_y;
        tile.my = y - start_y - background->my;
        crop_y = 0;
    } while (y < end_y);

    /* Backgrounds add the ordering offset and clamp negative word results.
     * Reload the work base at publication, as the original does. */
    ordering_index = priority + ot->offset;
    if (ordering_index < 0) ordering_index = 0;
    if (cursor != (unsigned long *)SdkWorkBase) {
        tag = &ot->org[ordering_index];
        cursor[-10] = *(unsigned long *)tag;
        ((GsOT_TAG *)(cursor - 10))->num = 9;
        *(unsigned long *)tag = (unsigned long)SdkWorkBase;
        tag->num = 0;
    }
    SdkWorkBase = (unsigned char *)cursor;
}
