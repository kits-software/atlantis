"""Render the two registered reflectance windows on a common scale."""
import json
from pathlib import Path
import numpy as np
from PIL import Image

from blanca_imagery import SRC, OUT, ROOT, sha

dest = ROOT/"plates/blanca17"
cube = np.load(SRC/"optical-cube.npz")
config = json.loads((SRC/"optical-cube.json").read_text())
if config["arraySha256"] != sha(SRC/"optical-cube.npz"):
    raise ValueError("Stale cube")

for i, month in enumerate(["may","aug"]):
    values = {k:cube[k][i]*config["reflectanceScale"] + config["reflectanceOffset"]
              for k in ("red", "green", "blue", "nir")}
    rgb = np.stack([values[k] for k in ("red","green","blue")], axis=-1)
    if not cube["valid"][i].all():
        raise ValueError("Unexpected gaps: display masks explicitly")
    image = np.rint(np.clip(rgb/.39,0,1)**.69*255).astype("uint8")
    Image.fromarray(image).save(dest/(month+".png"))
    ndvi = (values["nir"]-values["red"])/(values["nir"]+values["red"])
    ramp = [[91,62,47],[214,183,137],[242,237,204],[126,187,154],[9,85,84]]
    channels = [np.interp(ndvi,[0,.2,.4,.6,.8],x) for x in zip(*ramp)]
    Image.fromarray(np.stack(channels,axis=-1).round().astype("uint8")).save(dest/(month+"-ndvi.png"))
