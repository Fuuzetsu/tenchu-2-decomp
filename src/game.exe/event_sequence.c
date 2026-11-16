#include "file.h"
#include "sequence.h"

short RunEventSequence(void)
{
    LoadModule(EventModulePath);
    return (short)RunEventModule();
}
