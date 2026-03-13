import argparse
import numpy as np
import matplotlib.pyplot as plt
import cv2
import colour
import json
import os
import sys
from colour_checker_detection import detect_colour_checkers_segmentation

colour.plotting.colour_style()
colour.utilities.describe_environment()

RESULT = {}

# --------------------------------------------------
# Reference values
# --------------------------------------------------
REF_CC_CLASSIC_CIELAB = {
    "dark skin": np.array([37.54, 14.37, 14.92]),
    "light skin": np.array([64.66, 19.27, 17.5]),
    "blue sky": np.array([49.32, -3.82, -22.54]),
    "foliage": np.array([43.46, -12.74, 22.72]),
    "blue flower": np.array([54.94, 9.61, -24.79]),
    "bluish green": np.array([70.48, -32.26, -0.37]),
    "orange": np.array([62.73, 35.83, 56.5]),
    "purplish blue": np.array([39.43, 10.75, -45.17]),
    "moderate red": np.array([50.57, 48.64, 16.67]),
    "purple": np.array([30.1, 22.54, -20.87]),
    "yellow green": np.array([71.77, -24.13, 58.19]),
    "orange yellow": np.array([71.51, 18.24, 67.37]),
    "blue": np.array([28.37, 15.42, -49.8]),
    "green": np.array([54.38, -39.72, 32.27]),
    "red": np.array([42.43, 51.05, 28.62]),
    "yellow": np.array([81.8, 2.67, 80.41]),
    "magenta": np.array([50.63, 51.28, -14.12]),
    "cyan": np.array([49.57, -29.71, -28.32]),
    "white 9.5 (.05 D)": np.array([95.19, -1.03, 2.93]),
    "neutral 8 (.23 D)": np.array([81.29, -0.57, 0.44]),
    "neutral 6.5 (.44 D)": np.array([66.89, -0.75, -0.06]),
    "neutral 5 (.70 D)": np.array([50.76, -0.13, 0.14]),
    "neutral 3.5 (1.05 D)": np.array([35.63, -0.46, -0.48]),
    "black 2 (1.5 D)": np.array([20.64, 0.07, -0.46]),
}
COLOR_LIST = list(REF_CC_CLASSIC_CIELAB.keys())


ILLUMINANT_D65_XYZ = colour.xy_to_XYZ(
    colour.CCS_ILLUMINANTS["CIE 1931 2 Degree Standard Observer"]["D65"]
)

ILLUMINANT_D50_XYZ = colour.xy_to_XYZ(
    colour.CCS_ILLUMINANTS["CIE 1931 2 Degree Standard Observer"]["D50"]
)

D65 = colour.CCS_ILLUMINANTS["CIE 1931 2 Degree Standard Observer"]["D65"]
REFERENCE_COLOUR_CHECKER = colour.CCS_COLOURCHECKERS[
    "ColorChecker24 - After November 2014"
]


# --------------------------------------------------
# Utilities
# --------------------------------------------------
def rgb_linear_D65_to_lab_D50(rgb):
    """
    rgb: linear RGB in [0, 1], D65
    returns: Lab D50
    """
    rgb = np.asarray(rgb, dtype=float)

    # Linear sRGB → XYZ (D65)
    XYZ_D65 = colour.sRGB_to_XYZ(rgb)

    # use XYZ illuminants, not xy
    XYZ_D50 = colour.chromatic_adaptation(
        XYZ_D65,
        ILLUMINANT_D65_XYZ,
        ILLUMINANT_D50_XYZ,
        transform="Bradford",
    )

    Lab_D50 = colour.XYZ_to_Lab(XYZ_D50)
    return Lab_D50


def calculate_delta_e(lab1, lab2):
    """
    Calculate CIEDE2000 colour difference (ΔE00).
    lab1, lab2: iterable (L, a, b)
    """
    lab1 = np.asarray(lab1, dtype=float)
    lab2 = np.asarray(lab2, dtype=float)

    return float(colour.delta_E(lab1, lab2, method="CIE 2000"))


# --------------------------------------------------
# Homography
# --------------------------------------------------
def apply_homography(image, src_pts, out_size=(1200, 800)):
    w, h = out_size
    dst_pts = np.array(
        [[0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1]],
        dtype=np.float32,
    )
    H, _ = cv2.findHomography(src_pts, dst_pts)
    return cv2.warpPerspective(image, H, (w, h))


def show_homography_result(original, rectified, title="Homography Result"):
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


def generateOutput(result: dict, path: str):

    print("========RESULTS===========")
    i = 0
    for key, value in result.items():
        if key != "Avg_deltaE":
            print(key, " deltaE: ", value["deltaE"])
        i += 1
    print("Avg deltaE ", result["Avg_deltaE"])
    print("==========================")

    with open(path, "w") as f:
        json.dump(result, f, ensure_ascii=False)


# ------------------------------
# Core Logic
# ------------------------------
# def detect_colorchecker(
#     image_path, output_json_path, output_file_path, homography_config_path=None
# ):
#     """
#     Detects a ColorChecker in an image, computes ΔE2000 for each patch,
#     handles D65 → D50 adaptation automatically, and saves results to JSON.

#     Parameters
#     ----------
#     image_path : str
#         Path to input image.
#     output_json_path : str
#         Path to save JSON results.
#     homography_config_path : str, optional
#         Path to homography configuration JSON.

#     Returns
#     -------
#     bool
#         True if detection and calculation succeed, False otherwise.
#     """

#     # -----------------------------
#     # Read image as sRGB
#     # -----------------------------
#     img_srgb = colour.read_image(image_path)
#     print(
#         "Image details:",
#         "Min/max:",
#         img_srgb.min(),
#         img_srgb.max(),
#         "Shape:",
#         img_srgb.shape,
#     )

#     # -----------------------------
#     # Load homography config
#     # -----------------------------
#     use_homography = False
#     homography_pts = None
#     homography_size = (1200, 800)
#     if homography_config_path and os.path.exists(homography_config_path):
#         with open(homography_config_path, "r") as f:
#             cfg = json.load(f)
#         use_homography = bool(cfg.get("use_homography", False))
#         if use_homography:
#             homography_pts = np.array(cfg["homography_pts"], dtype=np.float32)
#             homography_size = tuple(cfg.get("homography_output_size", homography_size))

#     # Apply homography if needed
#     detection_image = (
#         apply_homography(img_srgb, homography_pts, homography_size)
#         if use_homography
#         else img_srgb
#     )
#     if use_homography:
#         show_homography_result(img_srgb, detection_image)

#     # -----------------------------
#     # Detect ColorChecker
#     # -----------------------------
#     data = detect_colour_checkers_segmentation(detection_image, additional_data=True)
#     if not data:
#         print("[ERROR] ColorChecker detection failed")
#         return False
#     print(f"Detected colour checkers: {len(data)}")

#     idx = 0
#     avg_delta = 0.0
#     SUB_INFO = {}

#     if len(data) < 1:
#         raise RuntimeError("ColorChecker detection failed")
#     swatches_xyY = []
#     for color in data[0].swatch_colours:

#         # Map the values to the range [0, 255]
#         color_rgb = (color * 255).astype(np.uint8)
#         # print("rgb shape:", np.asarray(color).shape, "value:", color)
#         color_cielab = rgb_linear_D65_to_lab_D50(color)
#         # print(color_cielab, 'ref ', REF_CC_CLASSIC_CIELAB[COLOR_LIST[idx]])
#         deltaE = calculate_delta_e(color_cielab, REF_CC_CLASSIC_CIELAB[COLOR_LIST[idx]])

#         RESULT[COLOR_LIST[idx]] = {
#             "deltaE": deltaE,
#             "colorRGB": color_rgb.tolist(),
#             "colorCIELAB": color_cielab.tolist(),
#         }
#         Lab = colour.Lab_to_XYZ(color_cielab)  # Lab_D50 → XYZ_D50
#         xyY = colour.XYZ_to_xyY(Lab)
#         swatches_xyY.append(xyY)

#         avg_delta += deltaE
#         idx += 1

#     avg_delta /= idx
#     print("===========================")
#     print("Result for ", image_path)
#     RESULT["Avg_deltaE"] = avg_delta
#     # print("avg ", avg_delta)
#     generateOutput(RESULT, output_json_path)


#     return True
def detect_colorchecker(
    image_path, output_json_path, output_file_path, homography_config_path=None
):
    # -----------------------------
    # Helper: preprocess image
    # -----------------------------
    def preprocess_for_detection(img):
        import cv2

        img_uint8 = (np.clip(img, 0, 1) * 255).astype(np.uint8)

        # CLAHE contrast enhancement
        lab = cv2.cvtColor(img_uint8, cv2.COLOR_RGB2LAB)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        lab[:, :, 0] = clahe.apply(lab[:, :, 0])
        enhanced = cv2.cvtColor(lab, cv2.COLOR_LAB2RGB).astype(np.float32) / 255.0

        # Gamma correction
        gamma_corrected = np.power(np.clip(img, 0, 1), 1.0 / 1.5)

        # Histogram stretching
        p2, p98 = np.percentile(img_uint8, (2, 98))
        stretched = np.clip((img - p2 / 255) / ((p98 - p2) / 255), 0, 1)

        return [img, enhanced, gamma_corrected, stretched]

    # -----------------------------
    # Helper: try detection with fallbacks
    # -----------------------------
    def try_detect_with_fallbacks(img):
        candidates = preprocess_for_detection(img)
        strategy_names = ["original", "CLAHE", "gamma_1.5", "histogram_stretch"]

        for candidate, name in zip(candidates, strategy_names):
            print(f"[INFO] Trying detection with: {name}")
            data = detect_colour_checkers_segmentation(candidate, additional_data=True)
            if data:
                print(f"[SUCCESS] Detected with strategy: {name}")
                return data
        return None

    # -----------------------------
    # Helper: sample patches from dewarped image
    # -----------------------------
    def extract_swatches_from_dewarped(img, rows=4, cols=6, patch_size=30):
        """
        Samples patch colours directly from an already-dewarped image.
        Assumes the checker fills the full image (e.g. 1200x800).
        """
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
                mean_colour = patch.mean(axis=(0, 1)).astype(np.float32)
                swatches.append(mean_colour)

        return swatches

    # -----------------------------
    # Read image as sRGB
    # -----------------------------
    img_srgb = colour.read_image(image_path)
    print(
        "Image details:",
        "Min/max:",
        img_srgb.min(),
        img_srgb.max(),
        "Shape:",
        img_srgb.shape,
    )

    # -----------------------------
    # Load homography config
    # -----------------------------
    use_homography = False
    homography_pts = None
    homography_size = (1200, 800)

    # if homography_config_path and os.path.exists(homography_config_path):
    #     with open(homography_config_path, "r") as f:
    #         cfg = json.load(f)
    #     use_homography = bool(cfg.get("use_homography", False))
    #     if use_homography:
    #         homography_pts = np.array(cfg["homography_pts"], dtype=np.float32)
    #         homography_size = tuple(cfg.get("homography_output_size", homography_size))
    if homography_config_path and os.path.exists(homography_config_path):
        try:
            with open(homography_config_path, "r") as f:
                cfg = json.load(f)
            print(f"[DEBUG] Raw config: {cfg}")
            use_homography = bool(cfg.get("use_homography", False))
            print(f"[DEBUG] use_homography: {use_homography}")
            if use_homography:
                homography_pts = np.array(cfg["homography_pts"], dtype=np.float32)
                homography_size = tuple(
                    cfg.get("homography_output_size", homography_size)
                )
                print(f"[DEBUG] homography_pts:\n{homography_pts}")
                print(f"[DEBUG] homography_size: {homography_size}")
        except json.JSONDecodeError as e:
            print(f"[ERROR] Failed to parse homography config: {e}")
            return False
    # -----------------------------
    # Apply homography if needed
    # -----------------------------
    detection_image = (
        apply_homography(img_srgb, homography_pts, homography_size)
        if use_homography
        else img_srgb
    )
    if use_homography:
        show_homography_result(img_srgb, detection_image)

    # -----------------------------
    # Detect ColorChecker (with preprocessing fallbacks)
    # -----------------------------
    data = try_detect_with_fallbacks(detection_image)

    # -----------------------------
    # Manual fallback using dewarped image grid
    # -----------------------------
    if not data:
        if use_homography:
            print(
                "[WARN] Auto-detection failed. "
                "Falling back to direct grid sampling on dewarped image."
            )
            swatch_colours = extract_swatches_from_dewarped(detection_image)

            class ManualData:
                pass

            mock = ManualData()
            mock.swatch_colours = swatch_colours
            data = [mock]
        else:
            print(
                "[ERROR] Auto-detection failed and no homography is set. "
                "Enable homography in your config so the checker fills the frame."
            )
            return False

    print(f"Detected colour checkers: {len(data)}")

    # -----------------------------
    # Compute ΔE2000 for each patch
    # -----------------------------
    idx = 0
    avg_delta = 0.0
    swatches_xyY = []

    for color in data[0].swatch_colours:
        color_rgb = (np.clip(color, 0, 1) * 255).astype(np.uint8)
        color_cielab = rgb_linear_D65_to_lab_D50(color)
        deltaE = calculate_delta_e(color_cielab, REF_CC_CLASSIC_CIELAB[COLOR_LIST[idx]])

        RESULT[COLOR_LIST[idx]] = {
            "deltaE": deltaE,
            "colorRGB": color_rgb.tolist(),
            "colorCIELAB": color_cielab.tolist(),
        }

        Lab = colour.Lab_to_XYZ(color_cielab)
        xyY = colour.XYZ_to_xyY(Lab)
        swatches_xyY.append(xyY)
        avg_delta += deltaE
        idx += 1

    avg_delta /= idx
    print("===========================")
    print("Result for", image_path)
    RESULT["Avg_deltaE"] = avg_delta

    generateOutput(RESULT, output_json_path)
    return True


# --------------------------------------------------
# CLI
# --------------------------------------------------
def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", required=True)
    parser.add_argument("--outputFilePath", required=True)
    parser.add_argument("--load", default="")
    parser.add_argument("--quiet", action="store_true", help="Do not show plot")
    return parser.parse_args()


if __name__ == "__main__":
    print("[INFO] Running colorcheckerclassic.py")
    args = parse_args()
    settings = {"show": args.quiet}
    output_json = (
        args.outputFilePath
        if args.outputFilePath.endswith(".json")
        else f"{args.outputFilePath}.json"
    )

    success = detect_colorchecker(
        args.source,
        output_json,
        args.outputFilePath,
        args.load if args.load else None,
    )

    sys.exit(0 if success else 1)
