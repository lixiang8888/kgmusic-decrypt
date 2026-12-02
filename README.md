# kgmusic-decrypt

酷狗 KGM 系列加密音乐（`.kgm` / `.kgma` / `.vpr`）解密工具，Node + 社区 WASM 内核，附带一套可自证「无损」的 FLAC 校验脚本。

## 特点

- 直接调用 unlock-music 生态的 `@xhacker/kgmwasm` 内核，覆盖 KGM 各代变体
- 输出标准 FLAC / MP3，**逐字节还原原始码流，不重新编码**
- 自带两级校验：帧头 CRC-8 帧链校验 + 解码后 PCM 与 STREAMINFO MD5 比对
- 单文件无依赖可直接跑，批量可拖拽

## 环境

- Node.js ≥ 18（实测 v22.22.2）
- Python 3（仅校验脚本需要）
- ffmpeg（仅 MD5 校验需要，`npm install` 会带上便携版）

## 安装

```bash
npm install
```

## 用法

**拖拽**：把 `.kgm` / `.kgma` / `.vpr` 拖到 `拖入解密.bat` 上，同目录生成 `xxx_decoded.flac`。

**命令行**：

```bash
node decode.mjs <输入文件> <输出文件> [扩展名]
# 例：
node decode.mjs "song_kgm.flac" "song.flac" kgm
```

第三个参数是原始扩展名（`kgm` / `kgma` / `vpr`），默认 `kgm`。

## 校验无损

```bash
# 1) 结构校验：帧链是否连续、样本数是否吻合
python verify_flac.py out.flac

# 2) 采样校验：解码成裸 PCM 后求 MD5，与文件头内嵌 MD5 对比
ffmpeg -v error -i out.flac -map 0:a -f s16le - | md5sum   # 16 bit
ffmpeg -v error -i out.flac -map 0:a -f s24le - | md5sum   # 24 bit
```

`verify_flac.py` 会打印 STREAMINFO 里的 MD5，两条命令的结果一致即为 bit-perfect。

## 实测样本

| 文件 | 规格 | 帧链校验 | PCM MD5 |
|---|---|---|---|
| 44.1 kHz / 16 bit | 4:04 / 959 kbps | 2610 帧全通过，样本数差 0 | 命中 |
| 96 kHz / 24 bit | 5:26 / 3670 kbps | 3824 帧全通过，样本数差 0 | 命中 |

两例解密后体积均只比加密原件小 1024 字节（被剥离的 KGM 头部），未做任何重采样或转码。

## 原理要点

- KGM 文件头 16 字节固定签名 `7C D5 32 EB 86 02 7F 4B A8 AF A6 8E 0F FF 99 14`，`0x10` 处为头部长度（通常 1024），`0x14` 处为版本号，`0x1C` 起 16 字节为每文件独立的密钥。
- **密钥流按数据在文件中的绝对偏移推进**，不是固定周期的重复异或。所以手写 `data[i] ^= key[i % 17]` 只能解出乱码——`decBlob(ptr, size, offset)` 的第三个参数就是为此存在的。
- 破解前后的体积差、以及解码后 PCM 的 MD5，是判断「是否无损」最直接的两个证据。

## 已知限制

- `.kgma` 依赖服务端鉴权，离线通常无法解密，会直接失败。
- 文件后缀不可信：真正的 FLAC 前 4 字节是 `66 4C 61 43`（`fLaC`），KGM 是 `7C D5 32 EB`。
- 高版本变体可能更新密钥调度，内核需同步升级（`npm update @xhacker/kgmwasm`）。

## 免责声明

仅供个人已购 / 已下载内容的本地播放备份使用，请勿分发解密后的音频文件。解密受 DRM 保护的内容可能违反平台服务条款，请自行承担使用风险。

## 致谢

- [unlock-music](https://git.unlock-music.dev/um/web) —— 格式识别与流程参考
- [@xhacker/kgmwasm](https://www.npmjs.com/package/@xhacker/kgmwasm) —— KGM 解密内核（Apache-2.0）
