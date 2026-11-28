# marble（Redmi Note 12 Turbo）Evolution X 内核：官方 KernelSU / SukiSU 内置版

给 Evolution X 12.4（`EvolutionX-17.0-20261126-marble-12.4-Official`）用的 **boot.img**，
把 ROM 内核里自带的 SukiSU 驱动**换成**下面两种之一，由 GitHub Actions 编译：

| 变体 | 内核里的驱动 | 该装哪个管理器 | 管理器证书 SHA-256 |
|---|---|---|---|
| `boot-kernelsu-official.img` | 官方 `tiann/KernelSU` **v3.3.1**（KSU_VERSION 32680） | 官方 KernelSU v3.3.1 (32680) | `c371061b…d2d6` |
| `boot-sukisu.img` | `SukiSU-Nova/SukiSU-Nova` **v3.0.0**（内核版本 35000） | SukiSU-Nova v3.0.0 | `947ae944…ee f` |

> **为什么原来装什么都显示“未安装”**：Evo X 这颗内核里写死的管理器证书白名单是
> `79e590113c4c4c0c222978e413a5faa801666957b1212a328e46c00c69821bf7`。
> 这个值正好等于 `SukiSU-Nova` **v3.0.0 源码里 Kbuild 的默认值**，而且它旁边的日志标签写的是
> `KernelSU-Next Manager signature hash` —— 也就是说这颗内核实际接受的是 **KernelSU-Next 的管理器**
> （作者编内核时没覆盖默认值），跟公开的 SukiSU-Nova APK（`947ae944…`）、官方 KernelSU（`c371061b…`）都对不上。
>
> 内核树 **自带** `drivers/kernelsu`（一份 KernelSU-Next v3.4.2 的分叉，编译日志里 tag fallback 就是 v3.4.2），
> 用的是它自己的默认白名单 `0x3e6 / 79e59011…`。
>
> 所以「不刷机」的出路是装 **KernelSU-Next v3.4.2 的管理器 APK**；
> 本仓库的两个变体则先 `rm -rf drivers/kernelsu` 把这棵自带的删掉，再换成官方 / SukiSU-Nova 的源码，
> 并把白名单钉死成对应 APK 的证书。

## 内核参数（两个变体一致，关键是别让 vendor 模块挂不上）

- 源码：`Evolution-X-Devices/kernel_xiaomi_sm8450` @ `413698a8f9b5`（= 手机上那颗内核的 commit）
- 配置：直接从设备 `/proc/config.gz` 导出（`configs/marble-evo-12.4.config`），只改三处：
  - `CONFIG_LOCALVERSION="-android15-8-g413698a8f9b5-4k"` → 与 `vendor_dlkm` 模块的 vermagic 一致
  - `CONFIG_TRIM_UNUSED_KSYMS=n` → 不被裁掉 vendor 模块需要的导出符号
  - `CONFIG_KSU=y` 换成上表的内置驱动
- 工具链：AOSP `clang-r510928`（`CONFIG_CLANG_VERSION=180000` 就是它，且 `CONFIG_WERROR=y`）
- 关掉了 `CONFIG_DEBUG_INFO_BTF`（CI 上不需要 pahole，出片更快）
- 打包：只替换 boot.img 里的 kernel，**原厂 ramdisk 原样保留**（`boot/ramdisk.lz4`），
  4096 字节 header 用原厂的（`boot/header.bin`），不带 AVB 尾巴（已解锁 bootloader）

## 用法

1. Actions → 选 `build-boot-kernelsu-official` 或 `build-boot-sukisu` → Run workflow，
   或者推一个 tag（`v*`）让两个 workflow 都跑、把两个镜像一起发到同一个 Release。
2. 下 Release / Artifacts 里的 `boot-*.img`。
3. 刷入（**先备份好自己的 boot**）：

   ```sh
   adb reboot bootloader
   fastboot flash boot boot-kernelsu-official.img   # 或 boot-sukisu.img
   fastboot reboot
   ```

4. 装对应管理器，打开应该显示“已安装”。

## 回滚

```sh
fastboot flash boot stock_boot.img   # 原厂 boot，自己提前 dump 一份
```

只动 boot 分区，system/vendor/userdata 不受影响。

## CI 里的自检

两个 workflow 都会在编译后校验：

- `utsrelease.h` 必须等于 `6.6.144-android15-8-g413698a8f9b5-4k`（否则 vendor 模块 vermagic 对不上，直接失败）
- `out/.config` 必须是 `CONFIG_KSU=y`
- 编出来的 `Image` 里必须恰好命中 1 次「该变体管理器的签名证书哈希」——防止编出来又是别人那套白名单
## 现状（2026-11-28）

**结论先说：这颗 ROM 内核算出来的符号 CRC 我们复现不出来，所以两个变体的 boot.img 都还不能刷。**

已确认的事实：

- ROM 内核里编进去的是 **KernelSU-Next v3.4.2**（内核源码树自带 `drivers/kernelsu`，日志 `tag fallback: v3.4.2`），
  管理器白名单是 Next 的默认值 `0x3e6 / 79e59011…`。
- 核对过 `KernelSU_Next_v3.4.2_33355-release.apk`：证书 DER **998 (0x3e6)**、SHA-256 **79e59011…**，**完全匹配**。
  → 想恢复 root 管理**不用刷机**，装这个 APK 即可。
- CI 已经能编出 Image：版本串 `6.6.144-android15-8-g413698a8f9b5-4k`、vermagic、KSU 版本/白名单全部校验通过。
- 卡在 ABI 门：`vendor_dlkm` 三个模块要求 213 个符号，**124 个 CRC 不一致**（另外 22 个是别的 vendor 模块导出的，属误报）。
  设备配置 vs CI 解析后的配置逐项比对只差 11 项（DEBUG_INFO、LOCALVERSION、TRIM_UNUSED_KSYMS、MODULE_SIG_PROTECT、clang 版本号），
  都不该影响 CRC → 要么是编译器（ROM 用 AOSP clang-r510928 = 18.0.0，CI 用 Ubuntu 18.1.3），
  要么 Evo 构建时还额外打了补丁。AOSP clang 那条路暂时被卡住：能找到的 GitHub 镜像用 Git LFS 存二进制，codeload 的 tarball 里只有 LFS 指针（`bin/clang.real` 只有 8 字节，报 `exec format error`）。

想让 CI 强行出图（**未通过 ABI 校验，刷了极可能触摸/相机/音频模块全挂**）：

```sh
gh workflow run build-kernelsu-official.yml -f enforce_abi=false
```
