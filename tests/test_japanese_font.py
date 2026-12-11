from pathlib import Path
import struct

root = Path(__file__).resolve().parent.parent
data = (root / "app/fonts/NotoSansCJK-JP.otf").read_bytes()


def u16(offset):
    return struct.unpack_from(">H", data, offset)[0]


def u32(offset):
    return struct.unpack_from(">I", data, offset)[0]


tables = {data[pos:pos + 4]: u32(pos + 8) for pos in range(12, 12 + u16(4) * 16, 16)}
cmap = tables[b"cmap"]
subtables = [cmap + u32(cmap + 4 + i * 8 + 4) for i in range(u16(cmap + 2))]


def has_character(code):
    for subtable in subtables:
        if u16(subtable) == 12:
            for i in range(u32(subtable + 12)):
                pos = subtable + 16 + i * 12
                first, last, glyph = struct.unpack_from(">III", data, pos)
                if first <= code <= last and glyph + code - first:
                    return True
        if u16(subtable) == 4 and code <= 0xffff:
            count = u16(subtable + 6) // 2
            ends = subtable + 14
            starts = ends + count * 2 + 2
            deltas = starts + count * 2
            offsets = deltas + count * 2
            for i in range(count):
                start, end = u16(starts + i * 2), u16(ends + i * 2)
                if start <= code <= end:
                    delta = u16(deltas + i * 2)
                    offset = u16(offsets + i * 2)
                    glyph = u16(offsets + i * 2 + offset + 2 * (code - start)) if offset else code
                    if glyph and (glyph + delta) & 0xffff:
                        return True
    return False


for character in "あ日呟熙":
    assert has_character(ord(character)), f"Japanese fallback lacks U+{ord(character):04X}"
assert not has_character(0x10ffff)
print("Japanese fallback: kana and both JIS kanji levels are present")

data = (root / "app/fonts/NotoSansCJK-SC.otf").read_bytes()
tables = {data[pos:pos + 4]: u32(pos + 8) for pos in range(12, 12 + u16(4) * 16, 16)}
cmap = tables[b"cmap"]
subtables = [cmap + u32(cmap + 4 + i * 8 + 4) for i in range(u16(cmap + 2))]
for character in "中浏齄":
    assert has_character(ord(character)), f"Simplified Chinese fallback lacks U+{ord(character):04X}"
print("Simplified Chinese fallback: both GB2312 hanzi levels are present")
