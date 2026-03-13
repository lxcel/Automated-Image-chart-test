# import cv2
# import glob
# import matplotlib.pyplot as plt
# import numpy as np
# import os
# import colour
# import argparse
# import imageio


# def parse_args_and_config():
#     parser = argparse.ArgumentParser(description="ColorCheckerClassic24")
#     parser.add_argument("--quiet", action="store_false")
#     parser.add_argument(
#         "--source",
#         type=str,
#         default="input/colour_scenario_1.png",
#         help="path to input image",
#     )
#     parser.add_argument(
#         "--outputFilePath",
#         type=str,
#         default="output/result_colour_scenario_1",
#         help="Filepath of generated results file",
#     )
#     parser.add_argument(
#         "--load",
#         type=str,
#         default=None,
#         help="path to homography config JSON",
#     )

#     args = parser.parse_args()
#     return args


# args = parse_args_and_config()
# settings = {"show": args.quiet}

# # from colour_checker_detection import (
# #     ROOT_RESOURCES_EXAMPLES,
# #     SETTINGS_SEGMENTATION_COLORCHECKER_CLASSIC,
# #     colour_checkers_coordinates_segmentation,
# #     detect_colour_checkers_segmentation,
# # )

# from colour_checker_detection import (
#     ROOT_RESOURCES_EXAMPLES,
#     SETTINGS_SEGMENTATION_COLORCHECKER_CLASSIC,
#     detect_colour_checkers_segmentation,
# )
# from colour_checker_detection.detection.segmentation import reformat_image

# colour.plotting.colour_style()

# colour.utilities.describe_environment()

# D65 = colour.CCS_ILLUMINANTS["CIE 1931 2 Degree Standard Observer"]["D65"]
# REFERENCE_COLOUR_CHECKER = colour.CCS_COLOURCHECKERS[
#     "ColorChecker24 - After November 2014"
# ]
# image = colour.cctf_decoding(colour.io.read_image(args.source))

# swatches_xyY = []

# # for colour_checker_swatches_data in detect_colour_checkers_segmentation(
# #     image, additional_data=True
# # ):
# #     swatch_colours, colour_checker_image, swatch_masks = (
# #         colour_checker_swatches_data.values
# #     )
# for swatch_data in detect_colour_checkers_segmentation(image, additional_data=True):
#     # Access attributes directly
#     swatch_colours = swatch_data.swatch_colours
#     colour_checker_image = swatch_data.colour_checker
#     swatch_masks = swatch_data.swatch_masks
#     # swatches_xyY = colour.XYZ_to_xyY(colour.RGB_to_XYZ(swatch_colours, "sRGB", D65))
#     # Convert detected swatches (0-1 sRGB) → linear RGB
#     swatches_xyY = colour.XYZ_to_xyY(colour.RGB_to_XYZ(swatch_colours, "sRGB", D65))

# if len(swatches_xyY) > 0:
#     colour_checker_rows = REFERENCE_COLOUR_CHECKER.rows
#     colour_checker_columns = REFERENCE_COLOUR_CHECKER.columns

#     colour_checker = colour.characterisation.ColourChecker(
#         os.path.basename(args.source),
#         dict(zip(REFERENCE_COLOUR_CHECKER.data.keys(), swatches_xyY)),
#         D65,
#         colour_checker_rows,
#         colour_checker_columns,
#     )
#     figure, axes = colour.plotting.plot_multi_colour_checkers(
#         [REFERENCE_COLOUR_CHECKER, colour_checker], **settings
#     )
#     figure.savefig(f"{args.outputFilePath}.png")

import cv2
import numpy as np
import os
import colour
import argparse
import json


def parse_args_and_config():
    parser = argparse.ArgumentParser(description="ColorCheckerClassic24")
    parser.add_argument("--quiet", action="store_false")
    parser.add_argument("--source", type=str, default="input/colour_scenario_1.png")
    parser.add_argument(
        "--outputFilePath", type=str, default="output/result_colour_scenario_1"
    )
    parser.add_argument("--load", type=str, default=None)
    return parser.parse_args()


args = parse_args_and_config()
settings = {"show": args.quiet}

from colour_checker_detection import (
    ROOT_RESOURCES_EXAMPLES,
    SETTINGS_SEGMENTATION_COLORCHECKER_CLASSIC,
    detect_colour_checkers_segmentation,
)

colour.plotting.colour_style()
colour.utilities.describe_environment()

D65 = colour.CCS_ILLUMINANTS["CIE 1931 2 Degree Standard Observer"]["D65"]
REFERENCE_COLOUR_CHECKER = colour.CCS_COLOURCHECKERS[
    "ColorChecker24 - After November 2014"
]


# -----------------------------
# Helper: apply homography
# -----------------------------
def apply_homography(img, pts, output_size=(1200, 800)):
    w, h = output_size
    dst = np.array([[0, 0], [w, 0], [w, h], [0, h]], dtype=np.float32)
    M = cv2.getPerspectiveTransform(pts, dst)
    img_uint8 = (np.clip(img, 0, 1) * 255).astype(np.uint8)
    warped = cv2.warpPerspective(img_uint8, M, (w, h))
    return warped.astype(np.float32) / 255.0


# -----------------------------
# Helper: sample patches from dewarped image
# -----------------------------
def extract_swatches_from_dewarped(img, rows=4, cols=6, patch_size=30):
    h, w = img.shape[:2]
    cell_w = w // cols
    cell_h = h // rows
    half = patch_size // 2
    swatches = []

    for r in range(rows):
        for c in range(cols):
            cx = c * cell_w + cell_w // 2
            cy = r * cell_h + cell_h // 2
            patch = img[cy - half : cy + half, cx - half : cx + half]
            swatches.append(patch.mean(axis=(0, 1)).astype(np.float32))

    return np.array(swatches)


# -----------------------------
# Read image and strip alpha
# -----------------------------
image = colour.cctf_decoding(colour.io.read_image(args.source))
if image.ndim == 3 and image.shape[2] == 4:
    image = image[:, :, :3]

# -----------------------------
# Apply homography
# -----------------------------
detection_image = image
if args.load and os.path.exists(args.load):
    with open(args.load, "r") as f:
        cfg = json.load(f)
    if cfg.get("use_homography", False):
        homography_pts = np.array(cfg["homography_pts"], dtype=np.float32)
        homography_size = tuple(cfg.get("homography_output_size", (1200, 800)))
        detection_image = apply_homography(image, homography_pts, homography_size)

# -----------------------------
# Detect or fall back to grid sampling
# -----------------------------
data = detect_colour_checkers_segmentation(detection_image, additional_data=True)

if data:
    swatch_colours = data[0].swatch_colours
else:
    print("[WARN] Auto-detection failed, falling back to grid sampling.")
    swatch_colours = extract_swatches_from_dewarped(detection_image)

# -----------------------------
# Compare against reference and save
# -----------------------------
swatches_xyY = colour.XYZ_to_xyY(colour.RGB_to_XYZ(swatch_colours, "sRGB", D65))

colour_checker = colour.characterisation.ColourChecker(
    os.path.basename(args.source),
    dict(zip(REFERENCE_COLOUR_CHECKER.data.keys(), swatches_xyY)),
    D65,
    REFERENCE_COLOUR_CHECKER.rows,
    REFERENCE_COLOUR_CHECKER.columns,
)

figure, axes = colour.plotting.plot_multi_colour_checkers(
    [REFERENCE_COLOUR_CHECKER, colour_checker], **settings
)
figure.savefig(f"{args.outputFilePath}.png")
print(f"[INFO] Output saved to {args.outputFilePath}.png")
