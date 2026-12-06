#include "file.h"

/* The repeated executable layouts reserve 80 bytes. BeginFileRead retains
 * its unchecked copy, including copies made before rejecting a busy read. */
char FileReadName[FILE_READ_NAME_BYTES] = {0};
