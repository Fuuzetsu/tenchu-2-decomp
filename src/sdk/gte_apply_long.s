# VECTOR *ApplyMatrixLV(MATRIX *matrix, VECTOR *input, VECTOR *output)
# Split signed magnitudes into 15-bit low parts and high parts. Each part is
# narrowed by IR1..IR3. Combine the unshifted high MACs times eight with low MACs
# shifted by twelve, using word-wrapped CPU arithmetic. This is not a full-width
# mathematical matrix multiply for arbitrary 32-bit inputs. INT_MIN also wraps.
.set noreorder
.set noat
.include "gte_macros.inc"
.include "sdk_matrix_load.inc"
.text
.globl ApplyMatrixLV
.type ApplyMatrixLV, @function
ApplyMatrixLV:
    sdk_load_rotation
    lw      $t0, 0($a1)
    lw      $t1, 4($a1)
    lw      $t2, 8($a1)

    bgez    $t0, .Lpositive_x
     nop
    negu    $t0, $t0
    sra     $t3, $t0, 15
    negu    $t3, $t3
    andi    $t0, $t0, 0x7fff
    b       .Lsplit_y
     negu   $t0, $t0
.Lpositive_x:
    sra     $t3, $t0, 15
    andi    $t0, $t0, 0x7fff
.Lsplit_y:
    bgez    $t1, .Lpositive_y
     nop
    negu    $t1, $t1
    sra     $t4, $t1, 15
    negu    $t4, $t4
    andi    $t1, $t1, 0x7fff
    b       .Lsplit_z
     negu   $t1, $t1
.Lpositive_y:
    sra     $t4, $t1, 15
    andi    $t1, $t1, 0x7fff
.Lsplit_z:
    bgez    $t2, .Lpositive_z
     nop
    negu    $t2, $t2
    sra     $t5, $t2, 15
    negu    $t5, $t5
    andi    $t2, $t2, 0x7fff
    b       .Ltransform_high
     negu   $t2, $t2
.Lpositive_z:
    sra     $t5, $t2, 15
    andi    $t2, $t2, 0x7fff
.Ltransform_high:
    mtc2    $t3, $9
    mtc2    $t4, $10
    mtc2    $t5, $11
    nop
    rtir0
    mfc2    $t3, $25
    mfc2    $t4, $26
    mfc2    $t5, $27
    mtc2    $t0, $9
    mtc2    $t1, $10
    mtc2    $t2, $11
    nop
    rtir12

    # The redundant-looking signed branches are the original CPU schedule.
    bgez    $t3, .Lpositive_high_x
     nop
    negu    $t3, $t3
    sll     $t3, $t3, 3
    b       .Lscale_high_y
     negu   $t3, $t3
.Lpositive_high_x:
    sll     $t3, $t3, 3
.Lscale_high_y:
    bgez    $t4, .Lpositive_high_y
     nop
    negu    $t4, $t4
    sll     $t4, $t4, 3
    b       .Lscale_high_z
     negu   $t4, $t4
.Lpositive_high_y:
    sll     $t4, $t4, 3
.Lscale_high_z:
    bgez    $t5, .Lpositive_high_z
     nop
    negu    $t5, $t5
    sll     $t5, $t5, 3
    b       .Lcombine
     negu   $t5, $t5
.Lpositive_high_z:
    sll     $t5, $t5, 3
.Lcombine:
    mfc2    $t0, $25
    mfc2    $t1, $26
    mfc2    $t2, $27
    addu    $t0, $t0, $t3
    addu    $t1, $t1, $t4
    addu    $t2, $t2, $t5
    sw      $t0, 0($a2)
    sw      $t1, 4($a2)
    sw      $t2, 8($a2)
    jr      $ra
     addu   $v0, $a2, $zero
.size ApplyMatrixLV, . - ApplyMatrixLV
