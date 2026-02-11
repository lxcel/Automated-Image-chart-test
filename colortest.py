# import argparse
# import numpy as np
# import json
# import os
# import imageio
# import matplotlib.pyplot as plt
# import colour
# from colour_checker_detection import detect_colour_checkers_segmentation

# # ----------------------------
# # Reference ColorChecker LAB (D50, 2°)
# # ----------------------------
# REF_LAB = np.array(
#     [
#         [37.54, 14.37, 14.92],
#         [64.66, 19.27, 17.50],
#         [49.32, -3.82, -22.54],
#         [43.46, -12.74, 22.72],
#         [54.94, 9.61, -24.79],
#         [70.48, -32.26, -0.37],
#         [62.73, 35.83, 56.50],
#         [39.43, 10.75, -45.17],
#         [50.57, 48.64, 16.67],
#         [30.10, 22.54, -20.87],
#         [71.77, -24.13, 58.19],
#         [71.51, 18.24, 67.37],
#         [28.37, 15.42, -49.80],
#         [54.38, -39.72, 32.27],
#         [42.43, 51.05, 28.62],
#         [81.80, 2.67, 80.41],
#         [50.63, 51.28, -14.12],
#         [49.57, -29.71, -28.32],
#         [95.19, -1.03, 2.93],
#         [81.29, -0.57, 0.44],
#         [66.89, -0.75, -0.06],
#         [50.76, -0.13, 0.14],
#         [35.63, -0.46, -0.48],
#         [20.64, 0.07, -0.46],
#     ]
# )
# NEUTRAL_IDX = [18, 19, 20, 21, 22, 23]  # Neutral patches

# # Illuminants
# ILL_D65_XYZ = colour.xy_to_XYZ(
#     list(colour.CCS_ILLUMINANTS["CIE 1931 2 Degree Standard Observer"]["D65"])
# )
# ILL_D50_XYZ = colour.xy_to_XYZ(
#     list(colour.CCS_ILLUMINANTS["CIE 1931 2 Degree Standard Observer"]["D50"])
# )


# # ----------------------------
# # Utilities
# # ----------------------------
# def read_image(path):
#     """Read image consistently across environments (Imageio)"""
#     img = imageio.v3.imread(path)
#     if img.dtype == np.uint8:
#         img = img.astype(np.float32) / 255.0
#     return img


# def apply_homography(image, src_pts, out_size=(1200, 800)):
#     """Rectify a skewed ColorChecker using homography"""
#     w, h = out_size
#     dst_pts = np.array(
#         [[0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1]], dtype=np.float32
#     )
#     H, _ = cv2.findHomography(src_pts, dst_pts)
#     return cv2.warpPerspective(image, H, (w, h))


# def show_homography_result(original, rectified, title="Homography Result"):
#     fig, axes = plt.subplots(1, 2, figsize=(12, 5))
#     axes[0].imshow(np.clip(original, 0, 1))
#     axes[0].set_title("Original Image")
#     axes[0].axis("off")
#     axes[1].imshow(np.clip(rectified, 0, 1))
#     axes[1].set_title("Rectified Image")
#     axes[1].axis("off")
#     plt.suptitle(title)
#     plt.tight_layout()
#     plt.show()


# def estimate_white_xyz_from_linear(swatch_linear):
#     """Estimate illuminant from neutral patches"""
#     neutrals = swatch_linear[NEUTRAL_IDX]
#     white_linear = neutrals.mean(axis=0)
#     return colour.RGB_to_XYZ(white_linear, colour.RGB_COLOURSPACES["sRGB"])


# # ----------------------------
# # Main pipeline
# # ----------------------------
# def evaluate_pipeline(image_path, output_path, use_homography=False):
#     # Optional homography points (adjust to your setup)
#     homography_pts = np.array(
#         [[401, 422], [1897, 403], [1743, 1267], [599, 1254]], dtype=np.float32
#     )

#     # Read image
#     img_srgb = read_image(image_path)
#     img_for_detection = img_srgb.copy()

#     # Apply homography if requested
#     if use_homography:
#         img_for_detection = apply_homography(img_for_detection, homography_pts)
#         show_homography_result(
#             img_srgb, img_for_detection, title="ColorChecker Homography Verification"
#         )

#     # Detect ColorChecker
#     detections = detect_colour_checkers_segmentation(
#         img_for_detection, additional_data=True
#     )
#     if not detections:
#         raise RuntimeError("ColorChecker not detected")
#     detection = detections[0]

#     # Swatches
#     swatch_srgb = np.asarray(detection.swatch_colours)
#     swatch_linear = colour.cctf_decoding(swatch_srgb, function="sRGB")

#     # Estimate illuminant from neutrals
#     src_white_xyz = estimate_white_xyz_from_linear(swatch_linear)

#     # Convert linear RGB → XYZ
#     XYZ = colour.RGB_to_XYZ(swatch_linear, colour.RGB_COLOURSPACES["sRGB"])

#     # Chromatic adaptation to D50
#     XYZ_D50 = colour.adaptation.chromatic_adaptation(
#         XYZ, ILL_D65_XYZ, ILL_D50_XYZ, method="Von Kries"
#     )

#     # XYZ → Lab (D50)
#     Lab = colour.XYZ_to_Lab(XYZ_D50, illuminant=ILL_D50_XYZ)

#     # ΔE2000 for each patch
#     deltaE_list = colour.delta_E(Lab, REF_LAB, method="CIE 2000")
#     avg_deltaE = np.mean(deltaE_list)

#     # Tabulate per patch
#     RESULT = {}
#     for idx, rgb in enumerate(swatch_srgb):
#         RESULT[f"Patch_{idx+1}"] = {
#             "deltaE2000": float(deltaE_list[idx]),
#             "colorRGB": (rgb * 255).astype(int).tolist(),
#             "colorLab": Lab[idx].tolist(),
#         }

#     # Save JSON results
#     with open(output_path, "w") as f:
#         json.dump(
#             {"average_deltaE2000": float(avg_deltaE), "per_patch": RESULT}, f, indent=2
#         )

#     print(f"[INFO] Average ΔE2000: {avg_deltaE:.2f}")
#     print(f"[INFO] Results saved to {output_path}")

#     # Plot comparison with reference
#     D65 = colour.CCS_ILLUMINANTS["CIE 1931 2 Degree Standard Observer"]["D65"]
#     REFERENCE = colour.CCS_COLOURCHECKERS["ColorChecker24 - After November 2014"]
#     swatches_xyY = colour.XYZ_to_xyY(colour.RGB_to_XYZ(swatch_srgb, "sRGB", D65))
#     measured_checker = colour.characterisation.ColourChecker(
#         name=os.path.basename(image_path),
#         data=dict(zip(REFERENCE.data.keys(), swatches_xyY)),
#         illuminant=D65,
#         rows=REFERENCE.rows,
#         columns=REFERENCE.columns,
#     )
#     figure, _ = colour.plotting.plot_multi_colour_checkers(
#         [REFERENCE, measured_checker], show=True
#     )
#     plot_path = os.path.splitext(output_path)[0] + "_comparison.png"
#     figure.savefig(plot_path, dpi=150)
#     print(f"[INFO] Comparison plot saved to {plot_path}")


# # ----------------------------
# # CLI
# # ----------------------------
# if __name__ == "__main__":
#     parser = argparse.ArgumentParser()
#     parser.add_argument("--image", required=True)
#     parser.add_argument("--output", default="result.json")
#     parser.add_argument("--homography", action="store_true", help="Apply homography")
#     args = parser.parse_args()

#     evaluate_pipeline(args.image, args.output, use_homography=args.homography)


import argparse
import numpy as np
import json
import cv2
import colour
from colour_checker_detection import detect_colour_checkers_segmentation
import matplotlib.pyplot as plt
import os

# ----------------------------
# Reference ColorChecker LAB (D50, 2°)
# ----------------------------
REF_LAB = np.array(
    [
        [37.54, 14.37, 14.92],
        [64.66, 19.27, 17.50],
        [49.32, -3.82, -22.54],
        [43.46, -12.74, 22.72],
        [54.94, 9.61, -24.79],
        [70.48, -32.26, -0.37],
        [62.73, 35.83, 56.50],
        [39.43, 10.75, -45.17],
        [50.57, 48.64, 16.67],
        [30.10, 22.54, -20.87],
        [71.77, -24.13, 58.19],
        [71.51, 18.24, 67.37],
        [28.37, 15.42, -49.80],
        [54.38, -39.72, 32.27],
        [42.43, 51.05, 28.62],
        [81.80, 2.67, 80.41],
        [50.63, 51.28, -14.12],
        [49.57, -29.71, -28.32],
        [95.19, -1.03, 2.93],
        [81.29, -0.57, 0.44],
        [66.89, -0.75, -0.06],
        [50.76, -0.13, 0.14],
        [35.63, -0.46, -0.48],
        [20.64, 0.07, -0.46],
    ]
)
# REF_CC_CLASSIC_CIELAB : dict = {
#     "dark skin": np.array([37.54, 14.37, 14.92]),
#     "light skin": np.array([64.66, 19.27, 17.5]),
#     "blue sky": np.array([49.32, -3.82, -22.54]),
#     "foliage": np.array([43.46, -12.74, 22.72]),
#     "blue flower": np.array([54.94, 9.61, -24.79]),
#     "bluish green": np.array([70.48, -32.26, -0.37]),
#     "orange": np.array([62.73, 35.83, 56.5]),
#     "purplish blue": np.array([39.43, 10.75, -45.17]),
#     "moderate red": np.array([50.57, 48.64, 16.67]),
#     "purple": np.array([30.1, 22.54, -20.87]),
#     "yellow green": np.array([71.77, -24.13, 58.19]),
#     "orange yellow": np.array([71.51, 18.24, 67.37]),
#     "blue": np.array([28.37, 15.42, -49.8]),
#     "green": np.array([54.38, -39.72, 32.27]),
#     "red": np.array([42.43, 51.05, 28.62]),
#     "yellow": np.array([81.8, 2.67, 80.41]),
#     "magenta": np.array([50.63, 51.28, -14.12]),
#     "cyan": np.array([49.57, -29.71, -28.32]),
#     "white 9.5 (.05 D)": np.array([95.19, -1.03, 2.93]),
#     "neutral 8 (.23 D)": np.array([81.29, -0.57, 0.44]),
#     "neutral 6.5 (.44 D)": np.array([66.89, -0.75, -0.06]),
#     "neutral 5 (.70 D)": np.array([50.76, -0.13, 0.14]),
#     "neutral 3.5 (1.05 D)": np.array([35.63, -0.46, -0.48]),
#     "black 2 (1.5 D)": np.array([20.64, 0.07, -0.46]),
# }

# ILL_D65 = colour.CCS_ILLUMINANTS['CIE 1931 2 Degree Standard Observer']['D65']
# ILL_D50 = colour.CCS_ILLUMINANTS['CIE 1931 2 Degree Standard Observer']['D50']
ILL_D65_XYZ = colour.xy_to_XYZ(
    list(colour.CCS_ILLUMINANTS["CIE 1931 2 Degree Standard Observer"]["D65"])
)

# D50 → XYZ
ILL_D50_XYZ = colour.xy_to_XYZ(
    list(colour.CCS_ILLUMINANTS["CIE 1931 2 Degree Standard Observer"]["D50"])
)

# Neutral patch indices (ColorChecker Classic)
NEUTRAL_IDX = [18, 19, 20, 21, 22, 23]


# ----------------------------
# Optional homography
# ----------------------------
def apply_homography(image, src_pts, out_size=(1200, 800)):
    """
    Rectifies a skewed ColorChecker to a rectangle.
    src_pts: 4 corner points (clockwise)
    """
    w, h = out_size
    dst_pts = np.array(
        [[0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1]], dtype=np.float32
    )

    H, _ = cv2.findHomography(src_pts, dst_pts)
    return cv2.warpPerspective(image, H, (w, h))


def show_homography_result(original, rectified, title="Homography Result"):
    """
    Display original vs homography-rectified image.
    """

    fig, axes = plt.subplots(1, 2, figsize=(12, 5))

    axes[0].imshow(np.clip(original, 0, 1))
    axes[0].set_title("Original Image")
    axes[0].axis("off")

    axes[1].imshow(np.clip(rectified, 0, 1))
    axes[1].set_title("After Homography (Rectified)")
    axes[1].axis("off")

    fig.suptitle(title)
    plt.tight_layout()
    plt.show()


# ----------------------------
# White estimation from neutrals
# ----------------------------
def estimate_white_xyz_from_linear(swatch_linear):
    neutrals = swatch_linear[NEUTRAL_IDX]
    white_linear = neutrals.mean(axis=0)
    return colour.RGB_to_XYZ(white_linear, colour.RGB_COLOURSPACES["sRGB"])


def show_colorcheck_comparison(args):
    """
    Plot reference vs detected ColorChecker in xyY space.
    """

    colour.plotting.colour_style()

    # Illuminant
    D65 = colour.CCS_ILLUMINANTS["CIE 1931 2 Degree Standard Observer"]["D65"]

    # Reference ColorChecker
    REFERENCE = colour.CCS_COLOURCHECKERS["ColorChecker24 - After November 2014"]

    # Detect ColorChecker
    detections = detect_colour_checkers_segmentation(args.image, additional_data=True)

    if not detections:
        raise RuntimeError("ColorChecker not detected")

    # Use first detected ColorChecker
    detection = detections[0]
    swatch_colours = detection.swatch_colours

    # Convert RGB → XYZ → xyY
    swatches_xyY = colour.XYZ_to_xyY(colour.RGB_to_XYZ(swatch_colours, "sRGB", D65))

    # Build measured ColorChecker object
    measured_checker = colour.characterisation.ColourChecker(
        name=os.path.basename(args.image),
        data=dict(zip(REFERENCE.data.keys(), swatches_xyY)),
        illuminant=D65,
        rows=REFERENCE.rows,
        columns=REFERENCE.columns,
    )

    # Plot comparison
    figure, axes = colour.plotting.plot_multi_colour_checkers(
        [REFERENCE, measured_checker],
        show=True,
    )

    # Save plot
    output_path = os.path.splitext(args.output)[0] + "_comparison.png"
    figure.savefig(output_path, dpi=150)

    print(f"[INFO] ColorChecker comparison saved to {output_path}")


# ----------------------------
# Main evaluation
# ----------------------------
def evaluate_pipeline1(image_path, output_path, use_homography):

    homography_pts = np.array(
        [
            [401, 422],  # top-left
            [1897, 403],  # top-right
            [1743, 1267],  # bottom-right
            [599, 1254],
        ],
        dtype=np.float32,
    )  # bottom-left
    # Read image as sRGB
    img_srgb = colour.read_image(image_path)
    img_for_detection = img_srgb.copy()
    print(f"Homography:{use_homography}")
    # Optional geometric rectification
    if use_homography:
        if homography_pts is None:
            raise ValueError("Homography points required.")
        img_for_detection = apply_homography(img_for_detection, homography_pts)
        show_homography_result(
            img_srgb, img_for_detection, title="ColorChecker Homography Verification"
        )
    # Detect ColorChecker
    detections = detect_colour_checkers_segmentation(
        img_for_detection, additional_data=True
    )
    print()
    print("Detection result:", detections)
    print("Type:", type(detections))
    if not detections:
        raise RuntimeError("ColorChecker not detected")

    detection = detections[0]
    swatch_srgb = np.asarray(detection.swatch_colours)
    swatch_linear = colour.cctf_decoding(swatch_srgb, function="sRGB")

    # Estimate illuminant from neutral patches
    src_white_xyz = estimate_white_xyz_from_linear(swatch_linear)

    # RGB → XYZ (camera assumed D65)
    XYZ = colour.RGB_to_XYZ(swatch_linear, colour.RGB_COLOURSPACES["sRGB"])

    # Chromatic adaptation to D50 (Bradford)
    XYZ_D50 = colour.chromatic_adaptation(
        XYZ, src_white_xyz, ILL_D50_XYZ, method="Von Kries"
    )

    # XYZ → LAB (D50)
    Lab = colour.XYZ_to_Lab(XYZ_D50, illuminant=ILL_D50_XYZ)

    # ΔE2000
    deltaE = colour.delta_E(Lab, REF_LAB, method="CIE 2000")

    results = {
        "Avg_DeltaE2000": float(np.mean(deltaE)),
        "DeltaE2000_per_patch": deltaE.tolist(),
    }

    with open(output_path, "w") as f:
        json.dump(results, f, indent=2)

    print("Average ΔE2000:", np.mean(deltaE))
    # Detection comparison
    # detection = detections[0]
    swatch_colours = detection.swatch_colours
    # Illuminant
    D65 = colour.CCS_ILLUMINANTS["CIE 1931 2 Degree Standard Observer"]["D65"]

    # Reference ColorChecker
    REFERENCE = colour.CCS_COLOURCHECKERS["ColorChecker24 - After November 2014"]

    # Convert RGB → XYZ → xyY
    swatches_xyY = colour.XYZ_to_xyY(colour.RGB_to_XYZ(swatch_colours, "sRGB", D65))

    # Build measured ColorChecker object
    measured_checker = colour.characterisation.ColourChecker(
        name=os.path.basename(args.image),
        data=dict(zip(REFERENCE.data.keys(), swatches_xyY)),
        illuminant=D65,
        rows=REFERENCE.rows,
        columns=REFERENCE.columns,
    )

    # Plot comparison
    figure, axes = colour.plotting.plot_multi_colour_checkers(
        [REFERENCE, measured_checker],
        show=True,
    )

    # Save plot
    output_path = os.path.splitext(args.output)[0] + "_comparison.png"
    figure.savefig(output_path, dpi=150)

    print(f"[INFO] ColorChecker comparison saved to {output_path}")


# ----------------------------
# CLI
# ----------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--image", required=True)
    parser.add_argument("--output", default="result.json")
    parser.add_argument("--homography", default=False)
    parser.add_argument("--quiet", action="store_false")
    args = parser.parse_args()
    evaluate_pipeline1(args.image, args.output, use_homography=args.homography)
