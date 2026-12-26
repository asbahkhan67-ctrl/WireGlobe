"""Pure-Python crisp multi-resolution WireGlobe Windows icon builder (zero external dependencies)."""

from __future__ import annotations

import math
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_ICO = ROOT / "assets" / "wireglobe.ico"
OUT_PNG = ROOT / "assets" / "wireglobe.png"
ICON_SIZES = [256, 64, 48, 32, 16]


def _png_chunk(tag: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(tag + data) & 0xFFFFFFFF
    return struct.pack("!I", len(data)) + tag + data + struct.pack("!I", crc)


def encode_png(width: int, height: int, rgba: bytearray) -> bytes:
    raw = bytearray()
    stride = width * 4
    for y in range(height):
        raw.append(0)
        raw.extend(rgba[y * stride : (y + 1) * stride])
    ihdr = struct.pack("!IIBBBBB", width, height, 8, 6, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", ihdr)
        + _png_chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        + _png_chunk(b"IEND", b"")
    )


def _paeth(a: int, b: int, c: int) -> int:
    p = a + b - c
    pa = abs(p - a)
    pb = abs(p - b)
    pc = abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    return b if pb <= pc else c


def decode_png_rgba(png_bytes: bytes) -> tuple[int, int, bytearray]:
    """Decode an 8-bit RGB or RGBA non-interlaced PNG into raw RGBA bytes."""
    if not png_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("Invalid PNG signature")
    pos = 8
    width = height = bit_depth = color_type = 0
    idat_parts: list[bytes] = []
    while pos + 8 <= len(png_bytes):
        length = struct.unpack("!I", png_bytes[pos : pos + 4])[0]
        tag = png_bytes[pos + 4 : pos + 8]
        chunk_data = png_bytes[pos + 8 : pos + 8 + length]
        pos += 12 + length
        if tag == b"IHDR":
            width, height, bit_depth, color_type, _c, _f, interlace = struct.unpack(
                "!IIBBBBB", chunk_data
            )
            if bit_depth != 8 or color_type not in (2, 6) or interlace != 0:
                raise ValueError(f"Unsupported PNG format (depth={bit_depth}, type={color_type})")
        elif tag == b"IDAT":
            idat_parts.append(chunk_data)
        elif tag == b"IEND":
            break

    bpp = 4 if color_type == 6 else 3
    stride = width * bpp
    raw = zlib.decompress(b"".join(idat_parts))
    rgba = bytearray(width * height * 4)
    prev = bytearray(stride)

    src_pos = 0
    for y in range(height):
        filt = raw[src_pos]
        src_pos += 1
        row = bytearray(raw[src_pos : src_pos + stride])
        src_pos += stride

        if filt == 1:
            for i in range(bpp, stride):
                row[i] = (row[i] + row[i - bpp]) & 0xFF
        elif filt == 2:
            for i in range(stride):
                row[i] = (row[i] + prev[i]) & 0xFF
        elif filt == 3:
            for i in range(stride):
                left = row[i - bpp] if i >= bpp else 0
                row[i] = (row[i] + ((left + prev[i]) >> 1)) & 0xFF
        elif filt == 4:
            for i in range(stride):
                left = row[i - bpp] if i >= bpp else 0
                up = prev[i]
                up_left = prev[i - bpp] if i >= bpp else 0
                row[i] = (row[i] + _paeth(left, up, up_left)) & 0xFF
        prev = row

        dst_base = y * width * 4
        if bpp == 4:
            rgba[dst_base : dst_base + width * 4] = row
        else:
            for x in range(width):
                si = x * 3
                di = dst_base + x * 4
                rgba[di] = row[si]
                rgba[di + 1] = row[si + 1]
                rgba[di + 2] = row[si + 2]
                rgba[di + 3] = 255

    return width, height, rgba


def downsample_rgba(src_w: int, src_h: int, src_rgba: bytearray, dst_size: int) -> bytearray:
    """High-quality area-box downsample for clean small favicon/taskbar icon sizes."""
    out = bytearray(dst_size * dst_size * 4)
    scale_x = src_w / dst_size
    scale_y = src_h / dst_size
    for dy in range(dst_size):
        sy0 = max(0, int(math.floor(dy * scale_y)))
        sy1 = min(src_h, max(sy0 + 1, int(math.ceil((dy + 1) * scale_y))))
        for dx in range(dst_size):
            sx0 = max(0, int(math.floor(dx * scale_x)))
            sx1 = min(src_w, max(sx0 + 1, int(math.ceil((dx + 1) * scale_x))))
            sum_r = sum_g = sum_b = sum_a = 0.0
            cnt = 0
            for sy in range(sy0, sy1):
                row_off = sy * src_w * 4
                for sx in range(sx0, sx1):
                    idx = row_off + sx * 4
                    a = src_rgba[idx + 3]
                    # Premultiply alpha so transparent corners never bleed dark halos
                    sum_r += src_rgba[idx] * a
                    sum_g += src_rgba[idx + 1] * a
                    sum_b += src_rgba[idx + 2] * a
                    sum_a += a
                    cnt += 1
            out_idx = (dy * dst_size + dx) * 4
            if sum_a > 1e-6:
                out[out_idx] = max(0, min(255, int(round(sum_r / sum_a))))
                out[out_idx + 1] = max(0, min(255, int(round(sum_g / sum_a))))
                out[out_idx + 2] = max(0, min(255, int(round(sum_b / sum_a))))
                out[out_idx + 3] = max(0, min(255, int(round(sum_a / cnt))))
    return out


def build_ico(png_blobs: list[tuple[int, bytes]]) -> bytes:
    header = struct.pack("<HHH", 0, 1, len(png_blobs))
    entries = bytearray()
    offset = 6 + 16 * len(png_blobs)
    for sz, blob in png_blobs:
        dim = 0 if sz >= 256 else sz
        entries.extend(struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(blob), offset))
        offset += len(blob)
    return header + bytes(entries) + b"".join(b for _, b in png_blobs)


def _blend(dst: tuple[float, float, float, float], src: tuple[float, float, float, float]) -> tuple[float, float, float, float]:
    sa = src[3]
    da = dst[3]
    out_a = sa + da * (1.0 - sa)
    if out_a <= 1e-6:
        return (0.0, 0.0, 0.0, 0.0)
    return (
        (src[0] * sa + dst[0] * da * (1.0 - sa)) / out_a,
        (src[1] * sa + dst[1] * da * (1.0 - sa)) / out_a,
        (src[2] * sa + dst[2] * da * (1.0 - sa)) / out_a,
        out_a,
    )


def _render_fallback_rgba(size: int) -> bytearray:
    """Minimal fallback vector renderer used only if assets/wireglobe.png is absent."""
    buf = bytearray(size * size * 4)
    for py in range(size):
        ny = (py + 0.5) / size * 2.0 - 1.0
        for px in range(size):
            nx = (px + 0.5) / size * 2.0 - 1.0
            q_x = abs(nx) - 0.56
            q_y = abs(ny) - 0.56
            sdf = math.hypot(max(q_x, 0.0), max(q_y, 0.0)) + min(max(q_x, q_y), 0.0) - 0.34
            if sdf > 0.03:
                continue
            aa = max(0.0, min(1.0, (0.02 - sdf) / 0.04))
            col = (8.0, 13.0, 24.0, aa)
            r = math.hypot(nx, ny)
            if r <= 0.62:
                col = _blend(col, (16.0, 62.0, 118.0, aa))
            if abs(r - 0.62) < 0.03:
                col = _blend(col, (56.0, 189.0, 248.0, 0.75 * aa))
            idx = (py * size + px) * 4
            buf[idx] = max(0, min(255, int(col[0])))
            buf[idx + 1] = max(0, min(255, int(col[1])))
            buf[idx + 2] = max(0, min(255, int(col[2])))
            buf[idx + 3] = max(0, min(255, int(col[3] * 255)))
    return buf


def main() -> None:
    OUT_ICO.parent.mkdir(parents=True, exist_ok=True)
    blobs: list[tuple[int, bytes]] = []

    if OUT_PNG.exists():
        src_w, src_h, src_rgba = decode_png_rgba(OUT_PNG.read_bytes())
        for s in ICON_SIZES:
            resized = downsample_rgba(src_w, src_h, src_rgba, s)
            blobs.append((s, encode_png(s, s, resized)))
    else:
        for s in ICON_SIZES:
            png = encode_png(s, s, _render_fallback_rgba(s))
            blobs.append((s, png))
            if s == 256:
                OUT_PNG.write_bytes(png)

    OUT_ICO.write_bytes(build_ico(blobs))
    print(f"[OK] Generated {OUT_ICO} ({OUT_ICO.stat().st_size:,} bytes) from {OUT_PNG.name}")


if __name__ == "__main__":
    main()
