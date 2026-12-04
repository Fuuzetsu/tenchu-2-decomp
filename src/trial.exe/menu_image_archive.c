#include "trial_menu.h"

/* Only the sprite teardown uses this bound; loading follows the archive. */
#undef MENU_IMAGE_COUNT
#define MENU_IMAGE_COUNT TRIAL_MENU_SPRITE_COUNT
#define SetMenuImageArchive SetTrialMenuImageArchive
#define MenuImages TrialMenuImages
#define MenuSprites TrialMenuSprites
#define MenuBackground TrialMenuBackground
#include "../menu.exe/image_archive.c"
