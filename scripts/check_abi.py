#!/usr/bin/env python3
"""用 vendor_dlkm 里模块记录的符号 CRC，校验新编出来的内核能不能加载它们。

vendor 模块的 __versions 段记录了每个它用到的导出符号的 CRC（CONFIG_MODVERSIONS）。
如果新内核同一个符号的 CRC 不同，模块加载时会直接报 "disagrees about version of symbol"，
表现为触摸/相机/音频这些模块全挂。所以在刷机前先比一遍。

用法: check_abi.py <out/Module.symvers> [verify/vendor-crcs.txt]
"""
import sys


def load_vendor(path):
    want = {}
    vermagic = None
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("vermagic "):
            vermagic = line.split(None, 1)[1].strip()
            continue
        crc, sym = line.split(None, 1)
        want[sym.strip()] = int(crc, 16)
    return want, vermagic


def load_symvers(path):
    have = {}
    for line in open(path, encoding="utf-8"):
        parts = line.rstrip("\n").split("\t")
        if len(parts) < 2:
            continue
        crc, sym = parts[0], parts[1]
        if not crc.startswith("0x"):
            continue
        have[sym] = int(crc, 16)
    return have


def main() -> int:
    if len(sys.argv) < 2:
        print("用法: check_abi.py <Module.symvers> [vendor-crcs.txt]")
        return 1
    symvers_path = sys.argv[1]
    vendor_path = sys.argv[2] if len(sys.argv) > 2 else "verify/vendor-crcs.txt"

    want, vermagic = load_vendor(vendor_path)
    have = load_symvers(symvers_path)
    print(f"vendor 模块需要 {len(want)} 个符号，新内核导出 {len(have)} 个")

    missing = sorted(s for s in want if s not in have)
    mismatch = sorted(s for s in want if s in have and have[s] != want[s])

    if vermagic:
        print(f"vendor 模块 vermagic: {vermagic}")

    if missing:
        print(f"\n[缺符号] {len(missing)} 个（模块会加载失败）:")
        for s in missing[:20]:
            print("   ", s)
    if mismatch:
        print(f"\n[CRC 不一致] {len(mismatch)} 个:")
        for s in mismatch[:20]:
            print(f"    {s}: 新内核 0x{have[s]:08x} / vendor 0x{want[s]:08x}")

    if missing or mismatch:
        print("\n结论：不能刷，会挂模块。")
        return 1
    print("\n结论：全部一致，可以刷。")
    return 0


if __name__ == "__main__":
    sys.exit(main())