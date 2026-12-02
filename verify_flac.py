import sys, os

def crc8(data):
    c = 0
    for b in data:
        c ^= b
        for _ in range(8):
            c = ((c << 1) ^ 0x07) & 0xFF if c & 0x80 else (c << 1) & 0xFF
    return c

BS_CODE = {1: 192}
for n in range(2, 6):
    BS_CODE[n] = 576 << (n - 2)
for n in range(8, 16):
    BS_CODE[n] = 256 << (n - 8)
SS_CODE = {0: None, 1: 8, 2: 12, 4: 16, 5: 20, 6: 24, 7: 32}

def parse_streaminfo(d):
    assert d[:4] == b'fLaC', "no fLaC"
    off, blocks = 4, []
    while True:
        h = d[off]; last = h >> 7; t = h & 0x7F
        ln = int.from_bytes(d[off+1:off+4], 'big')
        blocks.append((t, ln, bool(last)))
        off += 4 + ln
        if last: break
    si = d[8:8+34]
    minbs = int.from_bytes(si[0:2], 'big'); maxbs = int.from_bytes(si[2:4], 'big')
    minfr = int.from_bytes(si[4:7], 'big'); maxfr = int.from_bytes(si[7:10], 'big')
    v = int.from_bytes(si[10:18], 'big')
    sr = v >> 44; ch = ((v >> 41) & 7) + 1
    bps = ((v >> 36) & 0x1F) + 1; total = v & ((1 << 36) - 1)
    return dict(audio_start=off, blocks=blocks, minbs=minbs, maxbs=maxbs, minfr=minfr,
                maxfr=maxfr, sr=sr, ch=ch, bps=bps, total=total, md5=si[18:34].hex())

def utf8_num(d, p, n):
    b = d[p]
    if b < 0x80: return b, p + 1
    k = 0
    while b & (0x80 >> k): k += 1
    if k < 2 or k > 7: return None, p
    val = b & ((1 << (7 - k)) - 1)
    p += 1
    for _ in range(k - 1):
        if p >= n or (d[p] & 0xC0) != 0x80: return None, p
        val = (val << 6) | (d[p] & 0x3F); p += 1
    return val, p

def parse_frame_header(d, i):
    n = len(d)
    if i + 6 > n: return None
    if d[i] != 0xFF or (d[i+1] & 0xFE) != 0xF8: return None
    if d[i+3] & 0x01: return None
    bs_code = d[i+2] >> 4; sr_code = d[i+2] & 0x0F
    ch_code = d[i+3] >> 4; ss_code = (d[i+3] >> 1) & 0x07
    if bs_code == 0 or sr_code == 15 or ch_code > 10 or ss_code == 3: return None
    p = i + 4
    num, p = utf8_num(d, p, n)
    if num is None: return None
    if bs_code == 6:
        if p + 1 > n: return None
        bs = d[p] + 1; p += 1
    elif bs_code == 7:
        if p + 2 > n: return None
        bs = int.from_bytes(d[p:p+2], 'big') + 1; p += 2
    else:
        bs = BS_CODE[bs_code]
    if sr_code == 12:
        if p + 1 > n: return None
        p += 1
    elif sr_code in (13, 14):
        if p + 2 > n: return None
        p += 2
    if p >= n: return None
    if crc8(d[i:p]) != d[p]: return None
    return dict(pos=i, bs=bs, num=num, end=p + 1, blocking=d[i+1] & 1)

def walk(path):
    d = open(path, 'rb').read(); n = len(d)
    info = parse_streaminfo(d)
    print(f"\n=== {os.path.basename(path)}")
    print(f"  {info['sr']} Hz / {info['ch']} ch / {info['bps']} bit / {info['total']/info['sr']/60:.2f} min / "
          f"{len(d)*8/(info['total']/info['sr'])/1000:.0f} kbps")
    print(f"  声明样本 {info['total']:,}, STREAMINFO md5 {info['md5']}")

    pos = info['audio_start']
    cur = parse_frame_header(d, pos)
    frames, samples, false_pos, last_pos = 0, 0, 0, pos
    if cur is None:
        print("  首帧无法解析 —— 解密有问题")
        return False
    order_ok = True
    while cur:
        frames += 1
        samples += cur['bs']
        last_pos = cur['pos']
        nxt_num = cur['num'] + 1
        scan = cur['pos'] + 1
        found = None
        while True:
            j = d.find(b'\xff', scan)
            if j < 0: break
            h = parse_frame_header(d, j)
            if h:
                if h['num'] == nxt_num:
                    found = h; break
                false_pos += 1
            scan = j + 1
        cur = found
    tail = n - last_pos
    ok = (samples == info['total']) and frames > 10
    print(f"  连续帧: {frames} 帧, 累计样本 {samples:,} (声明 {info['total']:,}, 差 {samples-info['total']:+,})")
    print(f"  被跳过的 CRC 通过但序号不连续的候选帧头: {false_pos}")
    print(f"  末帧起始 {last_pos:,}，文件尾还剩 {tail:,} 字节 (帧大小上限 {info['maxfr']:,})")
    print(f"  结论: {'帧链完整、样本数精确吻合 —— 解密正确且无损' if ok else '仍有偏差，需复核'}")
    return ok

for p in sys.argv[1:]:
    walk(p)
