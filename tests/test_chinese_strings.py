import plistlib
import re
from pathlib import Path
import tomllib

ROOT = Path(__file__).resolve().parent.parent
source = (ROOT / "app/YZStrings.m").read_text()
pair = re.compile(r'@"((?:\\.|[^"\\])*)"\s*,\s*@"((?:\\.|[^"\\])*)"')
english = dict((key, value) for value, key in pair.findall(source[source.index("static NSDictionary *YZEnglish"):source.index("static NSDictionary *YZJapanese")]))
entries = pair.findall(source[source.index("static NSDictionary *YZChinese"):source.index("NSString *YZT(")])
chinese = dict((key, value) for value, key in entries)
assert len(entries) == len(chinese), "duplicate Chinese keys"

used = set()
for path in (ROOT / "app").glob("*.m"):
    used.update(re.findall(r'YZT\(@"((?:\\.|[^"\\])*)"\)', path.read_text()))
missing = (set(english) | used) - set(chinese)
assert not missing, f"Chinese strings missing: {sorted(missing)}"
for key, value in {"Настройки": "设置", "Язык": "语言", "Загрузки": "下载", "Избранное": "收藏"}.items():
    assert chinese.get(key) == value, f"unexpected translation: {key}"

placeholder = re.compile(r'%(?:\d+\$)?[-+ #0]*\d*(?:\.\d+)?(?:ll|l|z)?[@diufsg]')
for key, value in chinese.items():
    assert value, f"empty translation: {key}"
    assert placeholder.findall(key) == placeholder.findall(value), f"format mismatch: {key} -> {value}"

info = plistlib.loads((ROOT / "app/Info.plist").read_bytes())
assert info["CFBundleDevelopmentRegion"] == "ru"
assert set(info["CFBundleLocalizations"]) == {"en", "ru", "ja", "zh-Hans"}

for ipa in tomllib.loads((ROOT / "meow.toml").read_text())["ipa"].values():
    files = {(item["from"], item["to"]) for item in ipa.get("file", [])}
    assert ("app/zh-Hans.lproj/InfoPlist.strings", "zh-Hans.lproj/InfoPlist.strings") in files
permission_text = (ROOT / "app/zh-Hans.lproj/InfoPlist.strings").read_text()
for key in ("NSLocationWhenInUseUsageDescription", "NSMicrophoneUsageDescription", "NSSpeechRecognitionUsageDescription"):
    assert f'"{key}"' in permission_text

print(f"Chinese strings: {len(chinese)} keys, interface coverage, format arguments and permission descriptions passed")
