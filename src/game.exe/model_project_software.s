# ProjectModelVerticesSoftware(ModelPartHeader *part, MATRIX *matrix)
#
# Mode 5's CPU projector. Matrix coefficients are scaled by 1024, then
# each signed 64-bit vertex/coefficient product is shifted by 12 before
# the row is summed with translation using wrapping 32-bit arithmetic.
# Perspective multiplication keeps only its low 32 bits; signed division
# truncates toward zero. GTE H is read directly, with no RTPS operation.
#
# Output records are sequential, ignoring vertex pad/index fields. The
# decrement/bgez loop processes count+1 records for nonnegative counts
# and one for counts -2147483647..-1. INT_MIN wraps back to a positive
# counter after its first vertex. Retain the original decrement behavior.
#
# s0..fp hold the nine scaled matrix coefficients; t6..t8=translation,
# t0..t2=input XYZ, t3..t5=output XYZ, t9=remaining counter, at=depth cutoff.
# a0/a1 and a2 are product scratch and row sum. v0/v1 walk input/output.
# This handwritten leaf preserves its register plan, traps and delay slots.

.include "model_render_constants.inc"

.set noreorder
.set noat
.text

# Low 32 bits of the signed 64-bit product shifted right by twelve.
.macro shifted_product output, value, coefficient
    mult    \value, \coefficient
    mflo    $a0
    mfhi    $a1
    srl     $a0, $a0, 12
    sll     $a1, $a1, 20
    or      \output, $a0, $a1
.endm

.macro transform_row output, m0, m1, m2, translation
    shifted_product $a2, $t0, \m0
    shifted_product $a0, $t1, \m1
    addu    $a2, $a2, $a0
    shifted_product $a0, $t2, \m2
    addu    $a2, $a2, $a0
    addu    \output, $a2, \translation
.endm

.globl ProjectModelVerticesSoftware
.type ProjectModelVerticesSoftware, @function
ProjectModelVerticesSoftware:
    addiu   $sp, $sp, -0x30
    sw      $s0, 4($sp)
    sw      $s1, 8($sp)
    sw      $s2, 12($sp)
    sw      $s3, 16($sp)
    sw      $s4, 20($sp)
    sw      $s5, 24($sp)
    sw      $s6, 28($sp)
    sw      $s7, 32($sp)
    sw      $fp, 36($sp)
    lh      $s0, 0($a1)
    lh      $s1, 2($a1)
    lh      $s2, 4($a1)
    lh      $s3, 6($a1)
    lh      $s4, 8($a1)
    lh      $s5, 10($a1)
    lh      $s6, 12($a1)
    lh      $s7, 14($a1)
    lh      $fp, 16($a1)
    lw      $t6, 20($a1)
    lw      $t7, 24($a1)
    lw      $t8, 28($a1)
    sll     $s0, $s0, 10
    sll     $s1, $s1, 10
    sll     $s2, $s2, 10
    sll     $s3, $s3, 10
    sll     $s4, $s4, 10
    sll     $s5, $s5, 10
    sll     $s6, $s6, 10
    sll     $s7, $s7, 10
    sll     $fp, $fp, 10
    lui     $at, %hi(ModelDepthLimit)
    lw      $at, %lo(ModelDepthLimit)($at)
    lw      $v0, 12($a0)
    lw      $t9, 8($a0)
    lui     $v1, %hi(ModelVertexBuffer)
    lw      $v1, %lo(ModelVertexBuffer)($v1)
    sll     $at, $at, 4
    addiu   $at, $at, -MODEL_SOFTWARE_DEPTH_MARGIN
.Lproject_vertex:
    lh      $t0, 0($v0)
    lh      $t1, 2($v0)
    lh      $t2, 4($v0)
    transform_row $t5, $s6, $s7, $fp, $t8
    bgtz    $t5, .Lproject_front
     addiu  $a1, $zero, MODEL_SOFTWARE_REJECT
    addu    $t3, $zero, $zero
    j       .Lstore_vertex
     addu   $t4, $zero, $zero
.Lproject_front:
    transform_row $t3, $s0, $s1, $s2, $t6
    transform_row $t4, $s3, $s4, $s5, $t7
    cfc2    $t0, $26
    nop
    mult    $t0, $t3
    mflo    $t3
    nop
    nop
    div     $zero, $t3, $t5
    mflo    $t3

    # X outside [-160,160) sets bit 0, with original addiu wrapping.
    addiu   $a0, $t3, 160
    bltz    $a0, .Lclip_x
     addiu  $a0, $a0, -320
    bltz    $a0, .Lproject_y
     addiu  $a1, $zero, 0
.Lclip_x:
    addiu   $a1, $zero, MODEL_SOFTWARE_CLIP_X
.Lproject_y:
    mult    $t0, $t4
    mflo    $t4
    nop
    nop
    div     $zero, $t4, $t5
    mflo    $t4

    # Y uses a low-halfword mask, retaining its 65536-period wrap behavior.
    addiu   $a0, $t4, 128
    andi    $a0, $a0, 0xff00
    beqz    $a0, .Lclip_depth
     nop
    ori     $a1, $a1, MODEL_SOFTWARE_CLIP_Y
.Lclip_depth:
    # This is trapping SUB, unlike the wrapping transform additions.
    sub     $a0, $t5, $at
    bgtz    $a0, .Lstore_vertex
     nop
    addiu   $a1, $zero, MODEL_SOFTWARE_REJECT
.Lstore_vertex:
    sh      $t3, 0($v1)
    sh      $t4, 2($v1)
    sh      $t5, 4($v1)
    sh      $a1, 6($v1)
    addiu   $v0, $v0, 8
    addiu   $t9, $t9, -1
    bgez    $t9, .Lproject_vertex
     addiu  $v1, $v1, 8
    lw      $fp, 36($sp)
    lw      $s7, 32($sp)
    lw      $s6, 28($sp)
    lw      $s5, 24($sp)
    lw      $s4, 20($sp)
    lw      $s3, 16($sp)
    lw      $s2, 12($sp)
    lw      $s1, 8($sp)
    lw      $s0, 4($sp)
    addiu   $sp, $sp, 0x30
    jr      $ra
     nop
.size ProjectModelVerticesSoftware, .-ProjectModelVerticesSoftware

.purgem transform_row
.purgem shifted_product
