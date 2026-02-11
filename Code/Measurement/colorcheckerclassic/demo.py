import cv2
import glob
import matplotlib.pyplot as plt
import numpy as np
import os
import colour
import argparse
import imageio


def parse_args_and_config():
    parser = argparse.ArgumentParser(description="ColorCheckerClassic24")
    parser.add_argument("--quiet", action="store_false")
    parser.add_argument(
        "--source",
        type=str,
        default="input/colour_scenario_1.png",
        help="path to input image",
    )
    parser.add_argument(
        "--outputFilePath",
        type=str,
        default="output/result_colour_scenario_1",
        help="Filepath of generated results file",
    )
    parser.add_argument(
        "--load",
        type=str,
        default=None,
        help="path to homography config JSON",
    )

    args = parser.parse_args()
    return args


args = parse_args_and_config()
settings = {"show": args.quiet}

# from colour_checker_detection import (
#     ROOT_RESOURCES_EXAMPLES,
#     SETTINGS_SEGMENTATION_COLORCHECKER_CLASSIC,
#     colour_checkers_coordinates_segmentation,
#     detect_colour_checkers_segmentation,
# )

from colour_checker_detection import (
    ROOT_RESOURCES_EXAMPLES,
    SETTINGS_SEGMENTATION_COLORCHECKER_CLASSIC,
    detect_colour_checkers_segmentation,
)
from colour_checker_detection.detection.segmentation import reformat_image

colour.plotting.colour_style()

colour.utilities.describe_environment()

D65 = colour.CCS_ILLUMINANTS["CIE 1931 2 Degree Standard Observer"]["D65"]
REFERENCE_COLOUR_CHECKER = colour.CCS_COLOURCHECKERS[
    "ColorChecker24 - After November 2014"
]
image = colour.cctf_decoding(colour.io.read_image(args.source))

swatches_xyY = []

# for colour_checker_swatches_data in detect_colour_checkers_segmentation(
#     image, additional_data=True
# ):
#     swatch_colours, colour_checker_image, swatch_masks = (
#         colour_checker_swatches_data.values
#     )
for swatch_data in detect_colour_checkers_segmentation(image, additional_data=True):
    # Access attributes directly
    swatch_colours = swatch_data.swatch_colours
    colour_checker_image = swatch_data.colour_checker
    swatch_masks = swatch_data.swatch_masks
    # swatches_xyY = colour.XYZ_to_xyY(colour.RGB_to_XYZ(swatch_colours, "sRGB", D65))
    # Convert detected swatches (0-1 sRGB) → linear RGB
    swatches_xyY = colour.XYZ_to_xyY(colour.RGB_to_XYZ(swatch_colours, "sRGB", D65))

if len(swatches_xyY) > 0:
    colour_checker_rows = REFERENCE_COLOUR_CHECKER.rows
    colour_checker_columns = REFERENCE_COLOUR_CHECKER.columns

    colour_checker = colour.characterisation.ColourChecker(
        os.path.basename(args.source),
        dict(zip(REFERENCE_COLOUR_CHECKER.data.keys(), swatches_xyY)),
        D65,
        colour_checker_rows,
        colour_checker_columns,
    )
    figure, axes = colour.plotting.plot_multi_colour_checkers(
        [REFERENCE_COLOUR_CHECKER, colour_checker], **settings
    )
    figure.savefig(f"{args.outputFilePath}.png")
