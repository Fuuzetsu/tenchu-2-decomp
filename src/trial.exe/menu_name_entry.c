#include "trial_menu.h"
#include "menu.h"
#include "pad.h"
#include "audio.h"

static inline void SetNameEntryTextColor(int red, int green, int blue)
{
    MenuFontSprite->r = red;
    MenuFontSprite->g = green;
    MenuFontSprite->b = blue;
}

/* The keyboard has five rows and at most thirteen visible columns. Indices
 * advance down a column; the next column is drawn eighteen pixels to the left. */
int UpdateTrialNameEntry(void)
{
    int i, result;
    unsigned short previous_selection, previous_kanji_index, code;
    TrialMenuImageLayout *layout;

    SetNameEntryTextColor(0, 0, 0);
    result = TRIAL_MENU_NAME_ENTRY;
    layout = TrialMenuKeyboardLayout;
    if (TrialMenuInitializePage) {
        TrialMenuTextCursor = GetTrialMenuTextEnd(TrialMenuName, TrialMenuNameLength);
        TrialMenuKeyboardFirst = 0;
        TrialMenuKeyboardSelection = 0;
        TrialMenuInitializePage = 0;
        if (!TrialMenuFontRanges)
            TrialMenuKeyboardCategory = TRIAL_KEYBOARD_HIRAGANA;
        else if (TrialMenuKeyboardCategory == TRIAL_KEYBOARD_KANJI)
            TrialMenuKeyboardCategory = TRIAL_KEYBOARD_KANJI_INDEX;
        SelectTrialMenuFontTable(TrialMenuKeyboardCategory);
    }
    previous_selection = TrialMenuKeyboardSelection;
    previous_kanji_index = TrialMenuKanjiIndexSelection;
    if (TrialMenuPressedInput & MENU_BUTTON_CANCEL) {
        PlaySoundEffect(MENU_SOUND_CANCEL, 127);
        if (TrialMenuKeyboardCategory != TRIAL_KEYBOARD_KANJI) {
            if (TrialMenuTextCursor > 0) {
                /* Deletion shifts the whole 64-byte workspace, even when the
                 * edited field's capacity is shorter. */
                for (i = TrialMenuTextCursor; i < TRIAL_MENU_NAME_BYTES; i++)
                    TrialMenuName[i - 2] = TrialMenuName[i];
                TrialMenuName[TRIAL_MENU_NAME_BYTES - 2] = 0x81;
                TrialMenuName[TRIAL_MENU_NAME_BYTES - 1] = 0x40;
                TrialMenuTextCursor -= 2;
            }
        } else {
            TrialMenuKeyboardCategory = TRIAL_KEYBOARD_KANJI_INDEX;
            SelectTrialMenuFontTable(TRIAL_KEYBOARD_KANJI_INDEX);
            TrialMenuKeyboardFirst = 0;
            TrialMenuKeyboardSelection = TrialMenuKanjiIndexSelection;
        }
    } else if (TrialMenuPressedInput & MENU_BUTTON_CONFIRM) {
        PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
        if (TrialMenuKeyboardCategory != TRIAL_KEYBOARD_KANJI_INDEX) {
            if (TrialMenuKeyboardCategory == TRIAL_KEYBOARD_KANJI) {
                code = GetTrialMenuFontCode(TrialMenuKeyboardSelection);
                TrialMenuName[TrialMenuTextCursor++] = code;
                TrialMenuName[TrialMenuTextCursor++] = code >> 8;
            } else {
                TrialMenuName[TrialMenuTextCursor++] =
                    TrialMenuFontCodes[TrialMenuKeyboardSelection];
                TrialMenuName[TrialMenuTextCursor++] =
                    TrialMenuFontCodes[TrialMenuKeyboardSelection] >> 8;
            }
            if (TrialMenuTextCursor >= TrialMenuNameLength)
                TrialMenuTextCursor = TrialMenuNameLength - 2;
            if (TrialMenuKeyboardCategory == TRIAL_KEYBOARD_KANJI) {
                TrialMenuKeyboardCategory = TRIAL_KEYBOARD_KANJI_INDEX;
                SelectTrialMenuFontTable(TRIAL_KEYBOARD_KANJI_INDEX);
                TrialMenuKeyboardFirst = 0;
                TrialMenuKeyboardSelection = TrialMenuKanjiIndexSelection;
            }
        } else {
            SelectTrialMenuFontTable(TrialMenuKeyboardSelection + 5);
            if (TrialMenuFontGlyphCount) {
                TrialMenuKanjiIndexSelection = TrialMenuKeyboardSelection;
                TrialMenuKeyboardSelection = 0;
                TrialMenuKeyboardFirst = 0;
                TrialMenuKeyboardCategory = TRIAL_KEYBOARD_KANJI;
            } else
                SelectTrialMenuFontTable(TRIAL_KEYBOARD_KANJI_INDEX);
        }
    } else if (TrialMenuPressedInput & MENU_BUTTON_START) {
        PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
        TrimTrialMenuSpaces(TrialMenuName, TrialMenuNameLength);
        result = TRIAL_MENU_RETURN_PREVIOUS;
        TrialMenuNameAccepted = 1;
    } else if (TrialMenuPressedInput & PAD_RIGHT) {
        TrialMenuKeyboardSelection = previous_selection - TRIAL_KEYBOARD_ROWS;
        if (TrialMenuKeyboardSelection < 0)
            TrialMenuKeyboardSelection = previous_selection;
        else if (TrialMenuKeyboardSelection < TrialMenuKeyboardFirst)
            TrialMenuKeyboardFirst -= TRIAL_KEYBOARD_ROWS;
    } else if (TrialMenuPressedInput & PAD_LEFT) {
        TrialMenuKeyboardSelection = previous_selection + TRIAL_KEYBOARD_ROWS;
        if (TrialMenuKeyboardSelection >=
            TrialMenuFontGlyphCount / TRIAL_KEYBOARD_ROWS * TRIAL_KEYBOARD_ROWS + TRIAL_KEYBOARD_ROWS)
            TrialMenuKeyboardSelection = previous_selection;
        else if (TrialMenuKeyboardSelection >= TrialMenuFontGlyphCount)
            TrialMenuKeyboardSelection = TrialMenuFontGlyphCount - 1;
        if (TrialMenuKeyboardSelection >= TrialMenuKeyboardFirst + TRIAL_KEYBOARD_VISIBLE_GLYPHS)
            TrialMenuKeyboardFirst += TRIAL_KEYBOARD_ROWS;
    } else if (TrialMenuPressedInput & PAD_UP) {
        TrialMenuKeyboardSelection = (short)((short)previous_selection / TRIAL_KEYBOARD_ROWS) * TRIAL_KEYBOARD_ROWS
            + ((short)previous_selection + 4) % TRIAL_KEYBOARD_ROWS;
        if (TrialMenuKeyboardSelection >= TrialMenuFontGlyphCount)
            TrialMenuKeyboardSelection = TrialMenuFontGlyphCount - 1;
    } else if (TrialMenuPressedInput & PAD_DOWN) {
        TrialMenuKeyboardSelection = (short)((short)previous_selection / TRIAL_KEYBOARD_ROWS) * TRIAL_KEYBOARD_ROWS
            + ((short)previous_selection + 1) % TRIAL_KEYBOARD_ROWS;
        if (TrialMenuKeyboardSelection >= TrialMenuFontGlyphCount)
            TrialMenuKeyboardSelection = (short)(TrialMenuKeyboardSelection / TRIAL_KEYBOARD_ROWS) * TRIAL_KEYBOARD_ROWS;
    } else if (TrialMenuPressedInput & MENU_BUTTON_R1) {
        PlaySoundEffect(MENU_SOUND_CURSOR_ALT, 127);
        if (!TrialMenuName[TrialMenuTextCursor]) {
            TrialMenuName[TrialMenuTextCursor++] = 0x81;
            TrialMenuName[TrialMenuTextCursor++] = 0x40;
        } else
            TrialMenuTextCursor += 2;
        if (TrialMenuTextCursor >= TrialMenuNameLength)
            TrialMenuTextCursor = TrialMenuNameLength - 2;
    } else if (TrialMenuPressedInput & MENU_BUTTON_L1) {
        PlaySoundEffect(MENU_SOUND_CURSOR_ALT, 127);
        TrialMenuTextCursor -= 2;
        if (TrialMenuTextCursor < 0)
            TrialMenuTextCursor = 0;
    } else if (TrialMenuPressedInput & MENU_BUTTON_R2) {
        if (TrialMenuKeyboardCategory != TRIAL_KEYBOARD_KANJI) {
            PlaySoundEffect(MENU_SOUND_CURSOR_ALT, 127);
            TrialMenuKeyboardCategory = (TrialMenuKeyboardCategory + 1)
                % TRIAL_KEYBOARD_CATEGORY_COUNT;
            TrialMenuKeyboardSelection -= TrialMenuKeyboardFirst;
            TrialMenuKeyboardFirst = 0;
            SelectTrialMenuFontTable(TrialMenuKeyboardCategory);
            if (TrialMenuKeyboardSelection >= TrialMenuFontGlyphCount)
                TrialMenuKeyboardSelection = TrialMenuFontGlyphCount - 1;
        }
    } else if (TrialMenuPressedInput & MENU_BUTTON_L2) {
        if (TrialMenuKeyboardCategory != TRIAL_KEYBOARD_KANJI) {
            PlaySoundEffect(MENU_SOUND_CURSOR_ALT, 127);
            TrialMenuKeyboardCategory = (TrialMenuKeyboardCategory + 4)
                % TRIAL_KEYBOARD_CATEGORY_COUNT;
            TrialMenuKeyboardSelection -= TrialMenuKeyboardFirst;
            TrialMenuKeyboardFirst = 0;
            SelectTrialMenuFontTable(TrialMenuKeyboardCategory);
            if (TrialMenuKeyboardSelection >= TrialMenuFontGlyphCount)
                TrialMenuKeyboardSelection = TrialMenuFontGlyphCount - 1;
        }
    }
    if ((TrialMenuPressedInput & PAD_DIRECTIONS)
        && (TrialMenuKeyboardSelection != (short)previous_selection
            || TrialMenuKanjiIndexSelection != (short)previous_kanji_index))
        PlaySoundEffect(MENU_SOUND_CURSOR_ALT, 127);

    DrawBackground(TrialMenuPageBackground, 2047);
    DrawSprite(&TrialMenuNameSprite, 2);
    TrialMenuKeyboardLayout[0].x = 104
        - (TrialMenuKeyboardSelection - TrialMenuKeyboardFirst) / TRIAL_KEYBOARD_ROWS * 18;
    TrialMenuKeyboardLayout[0].y =
        (TrialMenuKeyboardSelection - TrialMenuKeyboardFirst) % TRIAL_KEYBOARD_ROWS * 18 - 21;
    for (i = 6; i < 11; i++)
        TrialMenuKeyboardLayout[i].r = TrialMenuKeyboardLayout[i].g = TrialMenuKeyboardLayout[i].b = 64;
    i = TrialMenuKeyboardCategory;
    if (i == TRIAL_KEYBOARD_KANJI)
        i = TRIAL_KEYBOARD_KANJI_INDEX;
    i += 6;
    TrialMenuKeyboardLayout[i].r = TrialMenuKeyboardLayout[i].g = TrialMenuKeyboardLayout[i].b = 160;
    if (TrialMenuKeyboardCategory == TRIAL_KEYBOARD_KANJI) {
        for (i = 0; i < TrialMenuFontGlyphCount - TrialMenuKeyboardFirst &&
                    i < TRIAL_KEYBOARD_VISIBLE_GLYPHS; i++)
            DrawMenuGlyph(GetTrialMenuFontCode(i + TrialMenuKeyboardFirst),
                          96 - i / TRIAL_KEYBOARD_ROWS * 18, i % TRIAL_KEYBOARD_ROWS * 18 - 29, 0);
    } else {
        for (i = 0; i < TrialMenuFontGlyphCount - TrialMenuKeyboardFirst &&
                    i < TRIAL_KEYBOARD_VISIBLE_GLYPHS; i++)
            DrawMenuGlyph(TrialMenuFontCodes[i + TrialMenuKeyboardFirst],
                          96 - i / TRIAL_KEYBOARD_ROWS * 18, i % TRIAL_KEYBOARD_ROWS * 18 - 29, 0);
    }
    DrawTrialMenuImageLayout(layout);
    TrialMenuKeyboardLayout[4].flags = 0;
    TrialMenuKeyboardLayout[5].flags = 0;
    DrawTrialMenuTextSpan(TrialMenuName, -120, -56, TrialMenuNameLength);
    /* The same full-width underscore marks the red cursor and black cells. */
    SetNameEntryTextColor(128, 64, 64);
    DrawMenuGlyph(0x5181, TrialMenuTextCursor * 8 - 120, -66, 0);
    SetNameEntryTextColor(0, 0, 0);
    for (i = 0; i < TrialMenuNameLength; i += 2)
        DrawMenuGlyph(0x5181, i * 8 - 120, -66, 0);
    SetNameEntryTextColor(128, 128, 128);
    if (TrialMenuKeyboardCategory == TRIAL_KEYBOARD_KANJI)
        DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_CONFIRM, MENU_PROMPT_CROSS_CANCEL,
                              MENU_PROMPT_START_FINISH);
    else
        DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_CONFIRM, MENU_PROMPT_CROSS_ERASE,
                              MENU_PROMPT_START_FINISH);
    return result;
}
