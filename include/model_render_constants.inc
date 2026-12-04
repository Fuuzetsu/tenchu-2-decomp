# Constants used by the game's handwritten model renderer. The C-facing
# model/draw headers describe the same formats; no SDK implementation is here.
.ifndef TENCHU2_MODEL_RENDER_CONSTANTS
.equ TENCHU2_MODEL_RENDER_CONSTANTS, 1

# Batched GTE projection outcodes occupy ProjectedVertex.flags.
.equ MODEL_CLIP_FAR, 2
.equ MODEL_CLIP_LEFT, 4
.equ MODEL_CLIP_RIGHT, 8
.equ MODEL_CLIP_TOP, 16
.equ MODEL_CLIP_BOTTOM, 32
.equ MODEL_CLIP_ZERO_DEPTH, 0xffff

# Software projection deliberately uses a different flag scheme.
.equ MODEL_SOFTWARE_CLIP_X, 1
.equ MODEL_SOFTWARE_CLIP_Y, 2
.equ MODEL_SOFTWARE_REJECT, 7
.equ MODEL_SOFTWARE_DEPTH_MARGIN, 4000

.equ MODEL_DRAW_MODE_MASK, 15
.equ MODEL_DRAW_SKIP_VERTEX_CLIP, 0x4000
.equ MODEL_FACE_BLEND_MASK, 0x60
.equ MODEL_FACE_FORCE_OPAQUE, 0x8000
.equ MODEL_FOG_DEPTH_RANGE, 256
.equ MODEL_SUBDIVIDE_DEPTH, 400
.equ MODEL_FAR_ORDERING_INDEX, 2046
.endif
