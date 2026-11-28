#!/usr/bin/env python3
"""用新 Image + 原 ramdisk 重打包 boot.img。

保留原厂 4096 字节 header（里面 kernel_addr/ramdisk_addr 等字段原样不动），
只把 kernel_size / ramdisk_size 改成本次的真实大小，然后按 4096 对齐拼接。
不带 AVB 尾巴：设备已解锁 bootloader，不需要签名。
"""
import struct
import sys

page = 4096


def main() -> int:
    if len(sys.argv) != 5:
        print("用法: pack_boot.py <header.bin> <Image> <ramdisk.lz4> <out.img>")
        return 1
    hdr_path, kernel_path, ramdisk_path, out_path = sys.argv[1:5]

    hdr = bytearray(open(hdr_path, "rb").read())
    if bytes(hdr[:8]) != b"ANDROID!":
        print("header 魔数不对")
        return 1
    if len(hdr) != page:
        print("header 大小不是 4096")
        return 1

    kernel = open(kernel_path, "rb").read()
    ramdisk = open(ramdisk_path, "rb").read()

    struct.pack_into("<I", hdr, 0x08, len(kernel))    # kernel_size
    struct.pack_into("<I", hdr, 0x10, len(ramdisk))   # ramdisk_size

    img = bytes(hdr) + kernel
    img += b"\0" * (-len(img) % page)
    img += ramdisk
    img += b"\0" * (-len(img) % page)

    with open(out_path, "wb") as f:
        f.write(img)

    print(f"kernel      {len(kernel)}")
    print(f"ramdisk     {len(ramdisk)}")
    print(f"boot.img    {len(img)} -> {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())