"""
Download the part of BDAPPV that train_model.py uses (about 1.5 GB) into data/bdappv/.

Source: https://zenodo.org/records/7347432 (CC BY 4.0; the Google photos in it
also fall under Google's own terms). The full archive is 8.2 GB in 8 pieces, so
this reads its index and fetches only the byte ranges it needs.

Run:  pip install requests && python ml/download_dataset.py
"""
import bisect
import io
import struct
import time
import zipfile
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

URL = "https://zenodo.org/records/7347432/files/bdappv.zip.%03d"
OUT = Path(__file__).resolve().parent.parent / "data" / "bdappv"
WANTED = {"google/img": 1.0e9, "google/mask": 1e12, "ign/img": 5e8, "ign/mask": 1e12}  # byte caps


class RemoteZip(io.RawIOBase):
    """The 8 pieces, read as one seekable file."""

    def __init__(self):
        sizes = []
        for i in range(1, 9):
            r = requests.head(URL % i, allow_redirects=True, timeout=60)
            r.raise_for_status()
            sizes.append(int(r.headers["content-length"]))
        self.offsets = [sum(sizes[:i]) for i in range(9)]
        self.pos = 0

    def seekable(self):
        return True

    def readable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, offset, whence=0):
        self.pos = offset + (0, self.pos, self.offsets[-1])[whence]
        return self.pos

    def readinto(self, buffer):
        data = self.fetch(self.pos, len(buffer))
        buffer[:len(data)] = data
        self.pos += len(data)
        return len(data)

    def fetch(self, start, length):
        end, out = min(start + length, self.offsets[-1]), b""
        while start < end:
            k = bisect.bisect_right(self.offsets, start) - 1
            stop = min(end, self.offsets[k + 1])
            span = f"bytes={start - self.offsets[k]}-{stop - self.offsets[k] - 1}"
            for attempt in range(6):
                try:
                    r = requests.get(URL % (k + 1), headers={"Range": span}, timeout=120)
                    if r.status_code == 206:
                        break
                    problem = f"status {r.status_code}"
                except requests.RequestException as e:
                    problem = e
                time.sleep(5 * (attempt + 1))
            else:
                raise IOError(f"Download failed ({problem}). Run the script again to continue.")
            out += r.content
            start = stop
        return out


def target(entry):
    _, source, kind, name = entry.filename.split("/")
    return OUT / f"{source}_{kind}" / Path(name).name


def save_block(remote, entries):
    start = entries[0].header_offset
    data = remote.fetch(start, entries[-1].header_offset + entries[-1].compress_size + 1000 - start)
    for e in entries:
        p = e.header_offset - start
        name_len, extra_len = struct.unpack("<HH", data[p + 26:p + 30])
        p += 30 + name_len + extra_len
        raw = data[p:p + e.compress_size]
        if e.compress_type == zipfile.ZIP_DEFLATED:
            raw = zlib.decompress(raw, -15)
        if zlib.crc32(raw) != e.CRC:
            raise IOError(f"{e.filename} arrived damaged, run the script again")
        target(e).write_bytes(raw)


def main():
    remote = RemoteZip()
    index = zipfile.ZipFile(io.BufferedReader(remote, 1 << 20)).infolist()
    blocks = []
    for folder, cap in WANTED.items():
        (OUT / folder.replace("/", "_")).mkdir(parents=True, exist_ok=True)
        files = sorted((e for e in index if e.filename.startswith(f"bdappv/{folder}/")
                        and e.filename.endswith(".png")), key=lambda e: e.header_offset)
        block, total = [], 0
        for e in files:
            if total > cap:
                break
            total += e.compress_size
            if target(e).exists() and target(e).stat().st_size == e.file_size:
                continue  # already here from an earlier run
            if block and e.header_offset - block[0].header_offset > 16e6:
                blocks.append(block)
                block = []
            block.append(e)
        if block:
            blocks.append(block)
    with ThreadPoolExecutor(6) as pool:
        for n, _ in enumerate(pool.map(lambda b: save_block(remote, b), blocks), 1):
            print(f"\r{n}/{len(blocks)} blocks", end="", flush=True)
    # Photos without an outline count as "no solar", so training must not start on half a download.
    (OUT / "complete").touch()
    print("\nSaved to", OUT)


if __name__ == "__main__":
    main()
