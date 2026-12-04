# Shared handwritten RTPT pipeline for the normal and zero-depth-clamped
# projectors. Macros name repeated clipping and batching operations; they do
# not reschedule instructions or add GTE latency padding.
#
# a0/a1=screen X/Y, a2=packed clip flags, a3=clip scratch; s2=depth limit.
# Clip bits in the output high halfword: 2=far, 4=left, 8=right,
# 16=top, 32=bottom; zero GTE depth sets all sixteen bits.

.include "model_render_constants.inc"

.macro model_vertex_flags xy, depth, clamp_zero
    srl     $a3, \depth, 4
.if \clamp_zero
    bnez    \depth, .Ldepth_nonzero_\@
     addu   $a2, $a1, $zero
    # For zero depth only, clamp to symmetric [-1023,1023] / [-511,511]
    # ranges before repacking XY.
    addiu   $a2, $a2, 512
    bgtz    $a2, .Lclamp_y_high_\@
     addu   $a3, $a0, $zero
    j       .Lclamp_x_low_\@
     addiu  $a1, $zero, -511
.Lclamp_y_high_\@:
    addiu   $a2, $a2, -1024
    bltz    $a2, .Lclamp_x_low_\@
     nop
    addiu   $a1, $zero, 511
.Lclamp_x_low_\@:
    addiu   $a3, $a3, 1024
    bgtz    $a3, .Lclamp_x_high_\@
     sll    \xy, $a1, 16
    j       .Lpack_clamped_xy_\@
     addiu  $a0, $zero, -1023
.Lclamp_x_high_\@:
    addiu   $a3, $a3, -2048
    bltz    $a3, .Lpack_clamped_xy_\@
     nop
    addiu   $a0, $zero, 1023
.Lpack_clamped_xy_\@:
    andi    $a0, $a0, 0xffff
    or      \xy, \xy, $a0
    j       .Lflags_done_\@
     lui    $a2, MODEL_CLIP_ZERO_DEPTH
.Ldepth_nonzero_\@:
.else
    beqz    \depth, .Lflags_done_\@
     lui    $a2, MODEL_CLIP_ZERO_DEPTH
.endif
    subu    $a3, $a3, $s2
    bgez    $a3, .Lclip_left_\@
     lui    $a2, MODEL_CLIP_FAR
    addu    $a2, $zero, $zero
.Lclip_left_\@:
    addiu   $a0, $a0, 160
    bgez    $a0, .Lclip_right_\@
     lui    $a3, MODEL_CLIP_LEFT
    j       .Lclip_top_\@
     or     $a2, $a2, $a3
.Lclip_right_\@:
    addiu   $a0, $a0, -320
    bltz    $a0, .Lclip_top_\@
     lui    $a3, MODEL_CLIP_RIGHT
    or      $a2, $a2, $a3
.Lclip_top_\@:
    addiu   $a1, $a1, 128
    bgez    $a1, .Lclip_bottom_\@
     lui    $a3, MODEL_CLIP_TOP
    j       .Lflags_done_\@
     or     $a2, $a2, $a3
.Lclip_bottom_\@:
    addiu   $a1, $a1, -256
    bltz    $a1, .Lflags_done_\@
     lui    $a3, MODEL_CLIP_BOTTOM
    or      $a2, $a2, $a3
.Lflags_done_\@:
    or      \depth, \depth, $a2
.endm

.macro model_load_triangle
    lwc2    $0, 0($v0)
    lwc2    $1, 4($v0)
    lwc2    $2, 8($v0)
    lwc2    $3, 12($v0)
    lwc2    $4, 16($v0)
    lwc2    $5, 20($v0)
.endm

# ABI: a0=ModelPartHeader*. GTE matrix/projection state is already set.
# v0/v1 walk input/output; t0/t2/t4 hold SXY0..2, t1/t3/t5 hold SZ1..3;
# t8 is mode bit 14, t9 is the signed-decrement vertex counter.
# The first vertex's unsigned pad chooses the output starting index.
# Always store a full triple, even for count zero; preload and project the
# next triple before clipping the current one, including the final iteration.
.macro model_project_batch name, clamp_zero
.set noreorder
.text
.globl \name
.type \name, @function
\name:
    addiu   $sp, $sp, -16
    sw      $s2, 4($sp)
    lw      $v0, 12($a0)
    lw      $t9, 8($a0)
    lui     $v1, %hi(ModelVertexBuffer)
    lw      $v1, %lo(ModelVertexBuffer)($v1)
    lui     $t8, %hi(ModelDrawMode)
    lhu     $t8, %lo(ModelDrawMode)($t8)
    addu    $t7, $zero, $zero  # Original scratch-register initialization.
    lhu     $t0, 6($v0)
    # Test mode bit 2, including wireframe mode 6; this is not a sky equality.
    andi    $t1, $t8, 4
    bnez    $t1, .Lload_first_triangle_\@
     ori    $s2, $zero, 0x8000
    lui     $s2, %hi(ModelDepthLimit)
    lw      $s2, %lo(ModelDepthLimit)($s2)
.Lload_first_triangle_\@:
    model_load_triangle
    andi    $t8, $t8, MODEL_DRAW_SKIP_VERTEX_CLIP
    sll     $t0, $t0, 3
    addu    $v1, $v1, $t0
    .word   0x4a280030  # RTPT
.Lprojected_triangle_\@:
    mfc2    $t0, $12
    mfc2    $t1, $17
    mfc2    $t2, $13
    mfc2    $t3, $18
    mfc2    $t4, $14
    mfc2    $t5, $19
    addiu   $v0, $v0, 24
    model_load_triangle
    sll     $a0, $t0, 16
    sra     $a0, $a0, 16
    .word   0x4a280030  # RTPT: lookahead runs before current results are stored.
    bnez    $t8, .Lstore_triangle_\@
     sra    $a1, $t0, 16
    model_vertex_flags $t0, $t1, \clamp_zero
    sll     $a0, $t2, 16
    sra     $a0, $a0, 16
    sra     $a1, $t2, 16
    model_vertex_flags $t2, $t3, \clamp_zero
    sll     $a0, $t4, 16
    sra     $a0, $a0, 16
    sra     $a1, $t4, 16
    model_vertex_flags $t4, $t5, \clamp_zero
.Lstore_triangle_\@:
    sw      $t0, 0($v1)
    sw      $t1, 4($v1)
    sw      $t2, 8($v1)
    sw      $t3, 12($v1)
    sw      $t4, 16($v1)
    sw      $t5, 20($v1)
    addiu   $t9, $t9, -3
    bgtz    $t9, .Lprojected_triangle_\@
     addiu  $v1, $v1, 24
    lw      $s2, 4($sp)
    addiu   $sp, $sp, 16
    jr      $ra
     nop
.size \name, .-\name
.endm
