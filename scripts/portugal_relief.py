"""Extract only requested DGT tiles, checking the full archive stream on its storage host."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import zipfile


def chunks(z):
    if len(z.infolist())!=1:
        raise ValueError("Check terrain members")
    info = z.infolist()[0]
    if (info.filename!="MDT10m2024_PTcontinente.tif" or info.file_size!=3722518665
            or info.CRC!=2735657898 or info.compress_type!=8):
        raise ValueError("Unexpected DGT release")
    with z.open(info) as src:
        head = src.read(202898)
        if head[:4]!=b"II*\0" or struct.unpack_from("<9d",head,202726)!=(10,10,0,0,0,0,-123000,277000,0):
            raise ValueError("Unexpected source geometry")
        offsets = struct.unpack_from("<25312I",head,101478)
        lengths = struct.unpack_from("<25312I",head,230)
        order = sorted((o,o+n,i) for i,(o,n) in enumerate(zip(offsets,lengths)))
        if (order[0][0]!=len(head) or order[-1][1]!=info.file_size
                or any(a[1]!=b[0] for a,b in zip(order,order[1:]))):
            raise ValueError("Invalid tile boundaries")
        yield head
        for start,end,i in order:
            if i in WANTED:
                data = src.read(end-start)
                yield struct.pack("<II",i,len(data))+data
            else:
                src.read(end-start)
        if src.read(1):
            raise ValueError("Unexpected trailing content")


def wanted(boxes):
    indices = set()
    for x,y,a,b in boxes.values():
        if not (a-x==5000 and b-y==4000 and -123000<=x<a<=162380 and -300920<=y<b<=277000):
            raise ValueError("Window bounds changed")
        for r in range((277000-b)//2560,(277000-y-1)//2560+1):
            for c in range((x+123000)//2560,(a+123000-1)//2560+1):
                indices.add(112*r+c)
    return indices


def emit():
    with zipfile.ZipFile("work/atlantis-data/open-data/portugal/dgt10.zip") as z:
        for chunk in chunks(z):
            sys.stdout.buffer.write(chunk)


def receive(boxes,check):
    from osgeo import gdal
    from source_archive import CACHE, SSH, host
    gdal.UseExceptions()
    code = Path(__file__).read_text().split("def receive(")[0]
    code += f"WANTED = wanted({boxes!r})\nemit()\n"
    blob = subprocess.check_output([*SSH,host(),"python3 -B -"],input=code.encode())
    buf = bytearray(blob[:202898])
    spans = set()
    i = len(buf)
    # Relocate the compressed tiles in a memory TIFF; put zeros everywhere unrequested.
    empty = bytes(25312*4)
    buf[230:101478] = empty
    buf[101478:202726] = empty
    while i<len(blob):
        tile,n = struct.unpack_from("<II",blob,i)
        i += 8
        if not (tile in WANTED-spans and 0<n<=400000 and i+n<=len(blob)):
            raise ValueError("Check returned DGT tile")
        spans.add(tile)
        struct.pack_into("<I",buf,101478+4*tile,len(buf))
        struct.pack_into("<I",buf,230+4*tile,n)
        buf.extend(blob[i:i+n])
        i += n
    if spans!=WANTED:
        raise ValueError("Missing tile")
    path = "/vsimem/dgt10-fragment.tif"
    gdal.FileFromMemBuffer(path,bytes(buf))
    try:
        ds = gdal.Open(path)
        if (ds.GetSpatialRef().GetAuthorityCode(None)!="3763" or ds.RasterXSize!=28538
                or ds.RasterYSize!=57792 or ds.GetRasterBand(1).GetNoDataValue()!=-9999):
            raise ValueError("Check terrain projection and nulls")
        for k,(x,y,a,b) in boxes.items():
            dest = CACHE/"portugal"/(k+"-dtm.tif")
            win = ((x+123000)//10,(277000-b)//10,500,400)
            if check:
                import numpy as np
                if not np.array_equal(ds.ReadAsArray(*win),gdal.Open(str(dest)).ReadAsArray()):
                    raise ValueError("Terrain mismatch: "+k)
            else:
                if dest.exists():
                    raise FileExistsError(dest)
                gdal.Translate(str(dest),ds,srcWin=win,creationOptions=["COMPRESS=DEFLATE","PREDICTOR=3"]).FlushCache()
        print(len(spans),"source tiles checked; byte-range stream",hashlib.sha256(blob).hexdigest())
    finally:
        gdal.Unlink(path)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    task = Path(__file__).resolve().parents[1]/"research/phase2/portugal-design.json"
    regions = json.loads(task.read_bytes())["terrain"]["windows"]
    WANTED = wanted(regions)
    receive(regions,parser.parse_args().check)
