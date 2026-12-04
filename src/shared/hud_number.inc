/* The packed RGB writes include the sprite's color padding byte. Drawing
 * restores the atlas U coordinate but retains position and shadow color. */
int DrawHudNumber(int value, short x, short y, int priority)
{
    int count = 0;
    int base;

    base = HudDigit.u;
    HudDigit.x = x;
    HudDigit.y = y;
    if (value == 0) {
        GsSPRITE *digit = &HudDigit;

        digit->u = base;
        *(unsigned long *)&digit->r = 0x80808080;
        DrawSprite(digit, priority);
        *(unsigned long *)&digit->r = 0;
        digit->x++;
        digit->y++;
        DrawSprite(digit, priority);
        count = 1;
    } else if (value < 0)
        value = -value;
    while (value) {
        GsSPRITE *digit = &HudDigit;

        *(unsigned long *)&digit->r = 0x80808080;
        digit->u = base + value % 10 * 4;
        DrawSprite(digit, priority);
        *(unsigned long *)&digit->r = 0;
        digit->x++;
        digit->y++;
        DrawSprite(digit, priority);
        digit->x -= 6;
        digit->y--;
        count++;
        value /= 10;
    }
    HudDigit.u = base;
    return count;
}
