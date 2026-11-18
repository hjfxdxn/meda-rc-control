"""Train compact left/right silhouette classifiers from labeled synthetic arrows."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

rng = np.random.default_rng(83)
samples = []
labels = []
for _ in range(1200):
    shoulder = int(rng.integers(19, 49))
    half = int(rng.integers(5, 16))
    tip = int(rng.integers(15, 26))
    im = Image.new("L", (64, 40))
    ImageDraw.Draw(im).polygon([(0,20-half),(shoulder,20-half),(shoulder,0),
                                (63,tip),(shoulder,39),(shoulder,20+half),(0,20+half)],fill=255)
    patch = np.asarray(im.resize((24,16),Image.Resampling.BOX)).astype(float)/255
    for label, sample in enumerate((patch[:,::-1], patch)):
        labels.append(label)
        samples.append(sample.ravel())
x = np.asarray(samples)
y = np.asarray(labels)*2-1
# Ridge least-squares linear classifier with mirror-balanced classes.
w = np.linalg.solve(x.T @ x + 8*np.eye(x.shape[1]), x.T @ y)
np.save(Path(__file__).with_name("arrow_weights.npy"), w.astype("float32"))
