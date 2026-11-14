# CompactOrderingTable(void)
#
# The renderer has 2,048 reverse-linked OT entries. Walk from org[2047]
# toward org[0], retaining packet counts and bypassing empty links when a
# later packet is reached. Trailing empty links are left in place.
#
# v0=current address, t0=current tag, t2=next address, t7=org[0].
# v1=last packet (initially org[2047]), t3=its count bits, t9=gap length.
# The signed count test deliberately treats high bytes 128..255 as empty.
# Handwritten instruction order and delay slots are retained.

.set noreorder
.text
.globl CompactOrderingTable
.type CompactOrderingTable, @function
CompactOrderingTable:
    lui     $t0, %hi(CurrentOrderingTable)
    lw      $t0, %lo(CurrentOrderingTable)($t0)
    addiu   $t9, $zero, 0
    lw      $t7, 4($t0)
    lui     $t4, 0xff00
    lui     $t5, 0x00ff
    ori     $t5, $t5, 0xffff
    and     $t7, $t7, $t5
    addiu   $v0, $t7, 0x1ffc
    lw      $t0, 0($v0)
    addu    $v1, $v0, $zero
    and     $t3, $t0, $t4
.Lvisit_tag:
    and     $t1, $t0, $t4
    blez    $t1, .Lnext_tag
     and    $t2, $t0, $t5
    blez    $t9, .Lremember_packet
     addiu  $t9, $zero, -1
    or      $t6, $t3, $v0
    sw      $t6, 0($v1)
.Lremember_packet:
    addu    $v1, $v0, $zero
    addu    $t3, $t1, $zero
.Lnext_tag:
    lw      $t0, 0($t2)
    addu    $v0, $t2, $zero
    bne     $v0, $t7, .Lvisit_tag
     addiu  $t9, $t9, 1
    jr      $ra
     nop
.size CompactOrderingTable, .-CompactOrderingTable
