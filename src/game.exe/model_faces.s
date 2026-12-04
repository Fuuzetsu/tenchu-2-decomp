# DrawModelFaces(ModelHeader *header)
#
# Handwritten, non-ABI triangle/quad handlers share live registers with the
# dispatcher. Reject common clip bits and nonpositive NCLIP area, then emit
# GPU packets through the seven-entry mode table. Modes 7..15 are unchecked
# and read beyond the table; do not invent fallback handlers.
#
# v0=face, v1=projected buffer, a0..a3=projected pointers/XY;
# t0..t3=depths, t4/t5=palette/page then scratch, t6=area/depth/OT offset;
# t7=OT origin plus signed bias*4, t8=packet cursor, t9=face counter;
# s0=palette, s1=far limit-256, s2=far limit, s3/s4=handler addresses.
# s7/fp are scratch color/opcode registers shared by the fog paths.

.set noreorder
.set noat
.text
.include "model_render_constants.inc"
.include "model_faces.inc"
.globl DrawModelFaces
.type DrawModelFaces, @function
DrawModelFaces:
    addiu   $sp, $sp, -48
    sw      $s0, 4($sp)
    sw      $s1, 8($sp)
    sw      $s2, 12($sp)
    sw      $s3, 16($sp)
    sw      $s4, 20($sp)
    sw      $s7, 24($sp)
    sw      $fp, 28($sp)
    lh      $t9, 10($a0)
    lw      $v0, 12($a0)
    lui     $v1, %hi(ModelVertexBuffer)
    lw      $v1, %lo(ModelVertexBuffer)($v1)
    lui     $t0, %hi(CurrentOrderingTable)
    lw      $t0, %lo(CurrentOrderingTable)($t0)
    lui     $t1, %hi(ModelDrawMode)
    lhu     $t1, %lo(ModelDrawMode)($t1)
    lui     $t2, %hi(ModelOrderingBias)
    lh      $t2, %lo(ModelOrderingBias)($t2)
    lui     $t8, %hi(SdkWorkBase)
    lw      $t8, %lo(SdkWorkBase)($t8)
    lui     $s2, %hi(ModelDepthLimit)
    lw      $s2, %lo(ModelDepthLimit)($s2)
    lui     $s0, %hi(CurrentModelColors)
    addiu   $s0, $s0, %lo(CurrentModelColors)
    addiu   $s1, $s2, -MODEL_FOG_DEPTH_RANGE
    lw      $t7, 4($t0)
    lw      $s0, 0($s0)
    lui     $s3, %hi(.Lface_modes)
    addiu   $s3, $s3, %lo(.Lface_modes)
    sll     $t2, $t2, 2
    addu    $t7, $t7, $t2
    andi    $t1, $t1, MODEL_DRAW_MODE_MASK
    sll     $t1, $t1, 3
    addu    $s3, $s3, $t1
    lw      $s4, 4($s3)
    lw      $s3, 0($s3)
    addiu   $v0, $v0, -28
.Lnext_face:
    blez    $t9, .Lfinish_faces
     addiu  $t9, $t9, -1
    addiu   $v0, $v0, 28
    lh      $a0, 20($v0)
    lh      $a1, 22($v0)
    lh      $a2, 24($v0)
    lh      $a3, 26($v0)
    addu    $a0, $a0, $v1
    addu    $a1, $a1, $v1
    addu    $a2, $a2, $v1
    lw      $t0, 4($a0)
    lw      $t1, 4($a1)
    lw      $t2, 4($a2)
    bgez    $a3, .Lquad_face
     addu   $a3, $a3, $v1
    and     $t4, $t0, $t1
    and     $t4, $t4, $t2
    srl     $t4, $t4, 16
    bnez    $t4, .Lnext_face
     nop
    lwc2    $12, 0($a0)
    lwc2    $13, 0($a1)
    lwc2    $14, 0($a2)
    lw      $t4, 0($v0)
    nop
    .word   0x4b400006  # NCLIP, original command bits.
    andi    $t0, $t0, 0xffff
    andi    $t1, $t1, 0xffff
    andi    $t2, $t2, 0xffff
    mfc2    $t6, $24
    srl     $t5, $t4, 16
    blez    $t6, .Lnext_face
     nop
    jr      $s3
     nop
.Lquad_face:
    lw      $t3, 4($a3)
    lwc2    $12, 0($a0)
    lwc2    $13, 0($a1)
    lwc2    $14, 0($a2)
    and     $t4, $t0, $t1
    and     $t4, $t4, $t2
    and     $t4, $t4, $t3
    srl     $t4, $t4, 16
    bnez    $t4, .Lnext_face
     lw     $t4, 0($v0)
    .word   0x4b400006  # NCLIP: quad orientation uses its first three vertices.
    andi    $t0, $t0, 0xffff
    andi    $t1, $t1, 0xffff
    andi    $t2, $t2, 0xffff
    andi    $t3, $t3, 0xffff
    mfc2    $t6, $24
    srl     $t5, $t4, 16
    blez    $t6, .Lnext_face
     nop
    jr      $s4
     nop
.Lfinish_faces:
    lui     $at, %hi(SdkWorkBase)
    sw      $t8, %lo(SdkWorkBase)($at)
    lw      $fp, 28($sp)
    lw      $s7, 24($sp)
    lw      $s4, 20($sp)
    lw      $s3, 16($sp)
    lw      $s2, 12($sp)
    lw      $s1, 8($sp)
    lw      $s0, 4($sp)
    addiu   $sp, $sp, 48
    jr      $ra
     nop

.Lface_modes:
    .word .Ltextured_triangle, .Ltextured_quad
    .word .Lfaded_triangle, .Lfaded_quad
    .word .Lfog_triangle, .Lfog_quad
    .word .Lopaque_near_triangle, .Lopaque_near_quad
    .word .Ltextured_triangle, .Lfar_quad
    .word .Ltextured_triangle, .Lfar_quad
    .word .Lwire_triangle, .Lwire_quad

.Ltextured_triangle:
    mtc2    $t0, $17
    mtc2    $t1, $18
    mtc2    $t2, $19
    sh      $t4, 14($t8)
    sh      $t5, 26($t8)
    .word   0x4b58002d  # AVSZ3; SDK initializes ZSF3 to 0x155.
    mfc2    $t6, $7
    andi    $t5, $t5, MODEL_FACE_BLEND_MASK
    srl     $t6, $t6, 2
    bnez    $t5, .Ltriangle_colors
     addiu  $t4, $zero, 0x36
.Lopaque_triangle:
    addiu   $t4, $zero, 0x34
.Ltriangle_colors:
    face_textured_vertices 0
    sb      $t4, 7($t8)
    sll     $t6, $t6, 2
    face_link_packet 9, 40
.Ltextured_quad:
    sh      $t4, 14($t8)
    sh      $t5, 26($t8)
    face_quad_depth
    andi    $t5, $t5, MODEL_FACE_BLEND_MASK
    bnez    $t5, .Lquad_colors
     addiu  $t4, $zero, 0x3e
.Lopaque_quad:
    addiu   $t4, $zero, 0x3c
.Lquad_colors:
    face_textured_vertices 1
    sb      $t4, 7($t8)
    sll     $t6, $t6, 2
    face_link_packet 12, 52
.Lfar_quad:
    sh      $t4, 14($t8)
    sh      $t5, 26($t8)
    face_textured_vertices 1
    addiu   $t4, $zero, 0x3c
    sb      $t4, 7($t8)
    addiu   $t6, $zero, (MODEL_FAR_ORDERING_INDEX * 4)  # Fixed OT entry 2046, plus caller bias.
    face_link_packet 12, 52

.Lfaded_triangle:
    mtc2    $t0, $17
    mtc2    $t1, $18
    mtc2    $t2, $19
    sh      $t4, 14($t8)
    sh      $t5, 26($t8)
    .word   0x4b58002d  # AVSZ3
    mfc2    $t6, $7
    nop
    srl     $t6, $t6, 2
    subu    $t4, $t6, $s1
    blez    $t4, .Lopaque_triangle
     nop
    face_fog_vertices 0, 0
    addiu   $t4, $zero, 0x34
    sb      $t4, 7($t8)
    sll     $t6, $t6, 2
    face_link_packet 9, 40
.Lfaded_quad:
    sh      $t4, 14($t8)
    sh      $t5, 26($t8)
    face_quad_depth
    subu    $t4, $t6, $s1
    blez    $t4, .Lopaque_quad
     nop
    face_fog_vertices 1, 0
    addiu   $t4, $zero, 0x3c
    sb      $t4, 7($t8)
    sll     $t6, $t6, 2
    face_link_packet 12, 52

.Lfog_triangle:
    sh      $t4, 14($t8)
    sh      $t5, 26($t8)
    andi    $t4, $t5, MODEL_FACE_FORCE_OPAQUE
    bnez    $t4, .Lopaque_near_triangle_body
     addiu  $fp, $zero, 0x36
    face_max_depth 0
    addiu   $t4, $t6, -MODEL_SUBDIVIDE_DEPTH
    blez    $t4, .Ltriangle_two_colors
     subu   $t4, $t6, $s1
    blez    $t4, .Lopaque_triangle
     nop
.Ltriangle_two_colors:
    face_fog_vertices 0, 1
    addiu   $t4, $t6, -MODEL_SUBDIVIDE_DEPTH
    bltz    $t4, .Lsubdivide_triangle
     sll    $t6, $t6, 2
    face_link_fog 0, 1
.Lfog_quad:
    sh      $t4, 14($t8)
    sh      $t5, 26($t8)
    andi    $t4, $t5, MODEL_FACE_FORCE_OPAQUE
    bnez    $t4, .Lopaque_near_quad_body
     addiu  $fp, $zero, 0x3e
    face_max_depth 1
    addiu   $t4, $t6, -MODEL_SUBDIVIDE_DEPTH
    blez    $t4, .Lquad_two_colors
     subu   $t4, $t6, $s1
    blez    $t4, .Lopaque_quad
     nop
.Lquad_two_colors:
    face_fog_vertices 1, 1
    addiu   $t4, $t6, -MODEL_SUBDIVIDE_DEPTH
    bltz    $t4, .Lsubdivide_quad
     sll    $t6, $t6, 2
    face_link_fog 1, 1
.Lopaque_near_triangle:
    sh      $t4, 14($t8)
    sh      $t5, 26($t8)
.Lopaque_near_triangle_body:
    addiu   $fp, $zero, 0x34
    face_max_depth 0
    addiu   $t4, $t6, -MODEL_SUBDIVIDE_DEPTH
    blez    $t4, .Ltriangle_opaque_colors
     subu   $t4, $t6, $s1
    blez    $t4, .Lopaque_triangle
     nop
.Ltriangle_opaque_colors:
    face_fog_vertices 0, 1
    addiu   $t4, $t6, -MODEL_SUBDIVIDE_DEPTH
    bltz    $t4, .Lsubdivide_triangle
     sll    $t6, $t6, 2
    face_link_fog 0, 0
.Lopaque_near_quad:
    sh      $t4, 14($t8)
    sh      $t5, 26($t8)
.Lopaque_near_quad_body:
    addiu   $fp, $zero, 0x3c
    face_max_depth 1
    addiu   $t4, $t6, -MODEL_SUBDIVIDE_DEPTH
    blez    $t4, .Lquad_opaque_colors
     subu   $t4, $t6, $s1
    blez    $t4, .Lopaque_quad
     nop
.Lquad_opaque_colors:
    face_fog_vertices 1, 1
    addiu   $t4, $t6, -MODEL_SUBDIVIDE_DEPTH
    bltz    $t4, .Lsubdivide_quad
     sll    $t6, $t6, 2
    face_link_fog 1, 0

.include "model_faces_wire.inc"
.include "model_faces_subdivide.inc"
.size DrawModelFaces, .-DrawModelFaces
