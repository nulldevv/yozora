#!/usr/bin/env python3
"""writes the fallback fonts of the catalog into app/fonts: the scripts and symbols Roboto lacks, so a page shows letters and not boxes.

small scripts are copied from a Noto directory (SIL OFL 1.1 or Apache 2.0, see app/NOTICE-Noto.txt). the four regions of Noto Sans CJK are cut down
to the everyday character sets of their national standards (JIS X 0208, both GB2312 levels, Big5 common, KS X 1001 hangul), since the catalog keeps
every font file in memory. a fifth face, Noto Sans CJK HK, holds the characters of the Hong Kong set (HKSCS) that the
Big5 cut of the TC face lacks: the written Cantonese of 嘅 喺 咗 啲 嗰 嘢 (the HKSCS extension) and the rest of Big5 (乜 佢 冇 咁 睇 掂 搵 靚), the
names of Hong Kong. it carries nothing else, the catalog reaches it for a character no other face has, and it has no layout features. needs fonttools (pip install fonttools brotli)

usage: make_fallback_fonts.py [--noto DIR] [--cjk FILE] [--out DIR] [--regions 0,1,2,3,4]
(--regions 4 writes the HK face alone, which leaves the other fonts of the directory as they are)"""
import argparse
import shutil
import sys
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTCollection

SMALL = [
    "NotoSans-Regular", "NotoSansArabic-Regular", "NotoSansHebrew-Regular", "NotoSansDevanagari-Regular", "NotoSansBengali-Regular",
    "NotoSansTamil-Regular", "NotoSansTelugu-Regular", "NotoSansKannada-Regular", "NotoSansMalayalam-Regular", "NotoSansGujarati-Regular",
    "NotoSansGurmukhi-Regular", "NotoSansOriya-Regular", "NotoSansSinhala-Regular", "NotoSansThai-Regular", "NotoSansLao-Regular",
    "NotoSansKhmer-Regular", "NotoSansMyanmar-Regular", "NotoSansGeorgian-Regular", "NotoSansArmenian-Regular", "NotoSansEthiopic-Regular",
    "NotoSansSymbols-Regular", "NotoSansSymbols2-Regular", "NotoSansMath-Regular",
]


def codes(codec, leads, trails=range(0x21, 0xff)):
    found = set()
    for lead in leads:
        for trail in trails:
            try:
                text = bytes([lead, trail]).decode(codec)
            except UnicodeDecodeError:
                continue
            if len(text) == 1:
                found.add(ord(text))
    return found


def ascii_and_punctuation():
    found = set(range(0x20, 0x7f))
    found |= set(range(0x3000, 0x3040)) | set(range(0xff00, 0xfff0)) | set(range(0x2010, 0x2030))
    return found


# written Cantonese that the HKSCS tables of python (2004) lack, added in later editions of the set
HKSCS_LATER = "嗮"


def hkscs_characters():
    """every character the HKSCS codec of python decodes from two bytes: Big5 and the Hong Kong extension, with the planes beyond the BMP"""
    found = set()
    for lead in range(0x81, 0xff):
        for trail in range(0x40, 0xff):
            try:
                text = bytes([lead, trail]).decode("big5hkscs")
            except UnicodeDecodeError:
                continue
            if len(text) == 1:
                found.add(ord(text))
    return found | {ord(character) for character in HKSCS_LATER}


def region_characters(index):
    base = ascii_and_punctuation()
    if index == 0:  # JP: kana, symbols and both levels of JIS X 0208 kanji
        return base | set(range(0x3040, 0x3100)) | codes("euc_jp", list(range(0xa1, 0xa9)) + list(range(0xb0, 0xf5)), range(0xa1, 0xff))
    if index == 1:  # KR: hangul syllables of KS X 1001 and its symbols
        return base | set(range(0x3130, 0x3190)) | codes("euc_kr", list(range(0xa1, 0xad)) + list(range(0xb0, 0xc9)), range(0xa1, 0xff))
    if index == 2:  # SC: GB2312 symbols and both levels of hanzi
        return base | codes("gb2312", list(range(0xa1, 0xaa)) + list(range(0xb0, 0xf8)), range(0xa1, 0xff))
    if index == 4:  # HK: what HKSCS has and the TC cut does not
        return hkscs_characters() - region_characters(3)
    # TC: Big5 symbols and the common characters
    return base | codes("big5", list(range(0xa1, 0xa4)) + list(range(0xa4, 0xc7)), list(range(0x40, 0x7f)) + list(range(0xa1, 0xff)))


def cut_cjk(source, out, regions):
    collection = TTCollection(str(source))
    # faces 0 to 4 are JP, KR, SC, TC and HK, the collection goes on with the mono faces
    for index, font in enumerate(collection.fonts[:5]):
        if index not in regions:
            continue
        family = font["name"].getDebugName(1)
        if not family or not family.startswith("Noto Sans CJK"):
            raise SystemExit(f"unexpected face {index} in {source}: {family}")
        options = subset.Options()
        # the HK face is only reached for a character no other face has, kerning and the vertical forms of the other faces serve the text around it
        options.layout_features = [] if index == 4 else ["*"]
        options.hinting = False
        options.desubroutinize = True
        options.notdef_outline = True
        options.name_IDs = [0, 1, 2, 3, 4, 6, 13, 14]
        subsetter = subset.Subsetter(options)
        subsetter.populate(unicodes=sorted(region_characters(index)))
        subsetter.subset(font)
        name = "NotoSansCJK-" + family.rsplit(" ", 1)[1] + ".otf"
        font.flavor = None
        font.save(str(out / name))
        print(f"{name}: {(out / name).stat().st_size} bytes, {len(font.getGlyphOrder())} glyphs")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--noto", default="/usr/share/fonts/noto")
    parser.add_argument("--cjk", default="/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc")
    parser.add_argument("--out", default=str(Path(__file__).resolve().parent.parent / "app" / "fonts"))
    parser.add_argument("--regions", default="0,1,2,3,4", help="the faces of Noto Sans CJK to cut: 0 JP, 1 KR, 2 SC, 3 TC, 4 HK")
    arguments = parser.parse_args()
    regions = {int(part) for part in arguments.regions.split(",") if part}
    if not regions or not regions <= {0, 1, 2, 3, 4}:
        raise SystemExit("--regions takes numbers from 0 to 4")
    out = Path(arguments.out)
    out.mkdir(parents=True, exist_ok=True)
    # the small fonts are copied only by a run that cuts every face
    for name in SMALL if regions == {0, 1, 2, 3, 4} else []:
        source = Path(arguments.noto) / f"{name}.ttf"
        if not source.is_file():
            raise SystemExit(f"missing {source}")
        shutil.copyfile(source, out / f"{name}.ttf")
    cut_cjk(Path(arguments.cjk), out, regions)


if __name__ == "__main__":
    sys.exit(main())
