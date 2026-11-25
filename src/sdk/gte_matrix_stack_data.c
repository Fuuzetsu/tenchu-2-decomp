#include "sdk_matrix_stack.h"

SdkMatrixStackStorage SdkMatrixStackState = {0};
SdkMatrixStackErrors SdkMatrixErrors = {
    "Error: Can't push matrix,stack(max 20) is full!\n",
    "Error: Can't pop matrix,stack is empty!\n"
};
