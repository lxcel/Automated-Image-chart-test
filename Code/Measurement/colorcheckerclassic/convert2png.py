from PIL import Image
import colour
import glob
import os
from pathlib import Path

COLOUR_CHECKER_IMAGE_PATHS = glob.glob(
    os.path.join('input', '*.jpg'))

for path in COLOUR_CHECKER_IMAGE_PATHS:
    filename = Path(path)
    filename_replace_ext = filename.with_suffix('.png')

    im1 = Image.open(path)

    # #weird my iphone picture is rotated
    # if 'iphone' in str(filename):
    #     im1 = im1.rotate(180, Image.NEAREST, expand = 1)

    if(im1.size[0] != 1920): # hardcoded to 1920 x 1080
        im1 = im1.resize((1920, 1080))
    im1.save(filename_replace_ext)
