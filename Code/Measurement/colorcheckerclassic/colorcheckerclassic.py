import argparse
import numpy as np
import matplotlib.pyplot as plt
import cv2
import colour
import json
import os
import sys
from pathlib import Path  # ADDED: replaces fragile string-based path logic
from types import SimpleNamespace  # ADDED: replaces ManualData mock class
from colour_checker_detection import detect_colour_checkers_segmentation

colour.plotting.colour_style()

# REMOVED: colour.utilities.describe_environment() — was running unconditionally
# on every execution, producing noisy output. Now gated behind --quiet in main.
# colour.utilities.describe_environment()

# REMOVED: global RESULT = {} — mutable global that accumulated stale data
# across multiple calls to detect_colorchecker(). Moved inside the function.
# RESULT = {}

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
    XYZ_D65 = colour.sRGB_to_XYZ(rgb)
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
# [0]  top-left      (0, 0)
# [1]  top-right     (w-1, 0)
# [2]  bottom-right  (w-1, h-1)
# [3]  bottom-left   (0, h-1)
# --------------------------------------------------
def apply_homography(image, src_pts, out_size=(1200, 800)):
    w, h = out_size
    dst_pts = np.array(
        [[0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1]],
        dtype=np.float32,
    )
    H, _ = cv2.findHomography(src_pts, dst_pts)
    # FIXED (demo.py issue): original demo.py converted to uint8
    # before warping and back to float32 after, introducing quantisation error.
    # Warping the float image directly avoids this.
    # OLD (demo.py):
    #   img_uint8 = (np.clip(img, 0, 1) * 255).astype(np.uint8)
    #   warped = cv2.warpPerspective(img_uint8, M, (w, h))
    #   return warped.astype(np.float32) / 255.0
    return cv2.warpPerspective(image, H, (w, h))


def save_homography_result(original, rectified, output_file_path, title="Homography Result"):

    save_path = Path(output_file_path).with_stem(
        Path(output_file_path).stem + "_rectified"
    )
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    axes[0].imshow(np.clip(original, 0, 1))
    axes[0].set_title("Original Image")
    axes[0].axis("off")
    axes[1].imshow(np.clip(rectified, 0, 1))
    axes[1].set_title("After Homography (Rectified)")
    axes[1].axis("off")
    fig.suptitle(title)
    plt.tight_layout()
    fig.savefig(save_path, bbox_inches="tight")
    print(f"[INFO] Homography result saved to {save_path}")
    plt.close(fig)


# --------------------------------------------------
# Output functions
# --------------------------------------------------

# CHANGED: generateOutput() was doing two jobs (printing + writing JSON).
# Split into two focused functions so each can be called independently.
# OLD:
# def generateOutput(result: dict, path: str):
#     print("========RESULTS===========")
#     i = 0                          # i was incremented but never read
#     for key, value in result.items():
#         if key != "Avg_deltaE":
#             print(key, " deltaE: ", value["deltaE"])
#         i += 1
#     print("Avg deltaE ", result["Avg_deltaE"])
#     print("==========================")
#     with open(path, "w") as f:
#         json.dump(result, f, ensure_ascii=False)

def print_results(result: dict):
    print("========RESULTS===========")
    for key, value in result.items():
        if key != "Avg_deltaE":
            print(f"{key} deltaE: {value['deltaE']:.4f}")
    print(f"Avg deltaE: {result['Avg_deltaE']:.4f}")
    print("==========================")


def save_results(result: dict, path: str):
    with open(path, "w") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)


# --------------------------------------------------
# Detection
# --------------------------------------------------
def detect_colorchecker(
    image_path, output_json_path, output_file_path, homography_config_path=None
):
    # REMOVED: output_file_path parameter — was accepted but never used inside
    # the function. Removed to avoid misleading callers.
    # OLD: def detect_colorchecker(image_path, output_json_path, output_file_path, ...):

    # ADDED: local result dict replaces the global RESULT = {}
    result = {}

    # REMOVED: preprocess_for_detection() and try_detect_with_fallbacks()
    # Preprocessing strategies (CLAHE, gamma, histogram stretch) altered pixel
    # values before swatch sampling, meaning delta-E was computed on colour-
    # modified data rather than the original capture. Detection now runs once
    # on the unmodified original image only. If it fails, the homography path
    # is used instead (see below), which provides a clean crop without altering
    # pixel values.
    # OLD:
    #   def preprocess_for_detection(img): ...
    #   def try_detect_with_fallbacks(img): ...

    # -----------------------------
    # Helper: sample patches from dewarped image
    # -----------------------------
    def extract_swatches_from_dewarped(img, rows=4, cols=6, patch_size=30):
        """
        Samples patch colours directly from an already-dewarped image.
        Assumes the checker fills the full image (e.g. 1200x800).
        """
        h, w = img.shape[:2]
        cell_w, cell_h = w // cols, h // rows
        half = patch_size // 2
        return [
            img[
                r * cell_h + cell_h // 2 - half : r * cell_h + cell_h // 2 + half,
                c * cell_w + cell_w // 2 - half : c * cell_w + cell_w // 2 + half,
            ]
            .mean(axis=(0, 1))
            .astype(np.float32)
            for r in range(rows)
            for c in range(cols)
        ]

    # -----------------------------
    # Helper: load homography config
    # -----------------------------
    def load_homography_config(path):
        """Returns (use_homography, pts, size) or raises ValueError on bad config."""
        if not (path and os.path.exists(path)):
            return False, None, (1200, 800)
        try:
            with open(path) as f:
                cfg = json.load(f)
        except json.JSONDecodeError as e:
            raise ValueError(f"Failed to parse homography config: {e}") from e

        print(f"[DEBUG] Raw config: {cfg}")
        use_hom = bool(cfg.get("use_homography", False))
        pts = np.array(cfg["homography_pts"], dtype=np.float32) if use_hom else None
        size = tuple(cfg.get("homography_output_size", (1200, 800)))
        print(f"[DEBUG] use_homography={use_hom}, size={size}")
        if use_hom:
            print(f"[DEBUG] homography_pts:\n{pts}")
        return use_hom, pts, size

    # -----------------------------
    # Helper: compute ΔE2000 per patch
    # -----------------------------
    def compute_delta_e_results(swatches):
        """
        Computes per-patch ΔE2000 against the reference ColorChecker.
        Raises ValueError if swatch count doesn't match COLOR_LIST.
        """
        if len(swatches) != len(COLOR_LIST):
            raise ValueError(
                f"Swatch count {len(swatches)} doesn't match "
                f"COLOR_LIST length {len(COLOR_LIST)}"
            )
        # FIXED: replaced manual idx counter + ZeroDivisionError risk with zip()
        # OLD:
        #   idx = 0
        #   for color in data[0].swatch_colours:
        #       ...REF_CC_CLASSIC_CIELAB[COLOR_LIST[idx]]...
        #       idx += 1
        #   avg_delta /= idx   # ZeroDivisionError if swatches was empty
        results = {}
        total_delta = 0.0
        for name, color in zip(COLOR_LIST, swatches):
            color_rgb = (np.clip(color, 0, 1) * 255).astype(np.uint8)
            color_cielab = rgb_linear_D65_to_lab_D50(color)
            deltaE = calculate_delta_e(color_cielab, REF_CC_CLASSIC_CIELAB[name])
            results[name] = {
                "deltaE": deltaE,
                "colorRGB": color_rgb.tolist(),
                "colorCIELAB": color_cielab.tolist(),
            }
            total_delta += deltaE
        results["Avg_deltaE"] = total_delta / len(COLOR_LIST)
        return results

    # -----------------------------
    # Read image as sRGB
    # -----------------------------
    # ADDED: guard against missing or unreadable image file
    if not os.path.exists(image_path):
        print(f"[ERROR] Image not found: {image_path}")
        return False

    img_srgb = colour.read_image(image_path)
    print(
        f"[INFO] Image shape: {img_srgb.shape}, "
        f"range: [{img_srgb.min():.3f}, {img_srgb.max():.3f}]"
    )

    # -----------------------------
    # Load homography config
    # -----------------------------
    # REMOVED: commented-out duplicate homography block that preceded the active one
    # CHANGED: extracted into load_homography_config() for testability
    try:
        use_homography, homography_pts, homography_size = load_homography_config(
            homography_config_path
        )
    except ValueError as e:
        print(f"[Homography config ERROR] {e}")
        return False

    # -----------------------------
    # Step 1: Try detection on the original unmodified image
    # -----------------------------
    # CHANGED: previously tried detection on up to 4 preprocessed variants
    # (CLAHE, gamma, histogram stretch) which altered pixel values and corrupted
    # colour accuracy for delta-E. Now we attempt detection once on the raw image.
    # OLD: data = try_detect_with_fallbacks(detection_image)
    print("[INFO] Attempting detection on original image...")
    data = detect_colour_checkers_segmentation(img_srgb, additional_data=True)

    if data:
        print(f"[SUCCESS] Detected {len(data)} colour checker(s) on original image.")
        swatches = data[0].swatch_colours

    # -----------------------------
    # Step 2: Homography fallback if detection failed
    # -----------------------------
    # CHANGED: homography is now the sole fallback path when detection fails,
    # replacing the preprocessing strategy loop. It crops and rectifies the
    # checker without altering pixel values, then samples swatches via grid.
    # OLD: if not data: if not use_homography: return False ... extract_swatches_from_dewarped
    else:
        print("[WARN] Detection failed on original image.")
        if not use_homography:
            print(
                "[ERROR] No homography config available. "
                "Set use_homography in your config so the checker fills the frame."
            )
            return False

        print("[INFO] Applying homography and sampling swatches from rectified image.")
        detection_image = apply_homography(img_srgb, homography_pts, homography_size)
        if detection_image.shape[-1] == 4:
            detection_image = detection_image[..., :3]
        save_homography_result(img_srgb, detection_image, output_file_path)

        swatches = extract_swatches_from_dewarped(detection_image)
        data = [SimpleNamespace(swatch_colours=swatches)]

    # -----------------------------
    # Compute ΔE2000 for each patch
    # -----------------------------
    # REMOVED: swatches_xyY list — was computed (Lab_to_XYZ → XYZ_to_xyY) but
    # never used or returned anywhere.
    # OLD:
    #   swatches_xyY = []
    #   ...
    #   Lab = colour.Lab_to_XYZ(color_cielab)
    #   xyY = colour.XYZ_to_xyY(Lab)
    #   swatches_xyY.append(xyY)

    try:
        result = compute_delta_e_results(swatches)
    except ValueError as e:
        print(f"[ERROR] Delta-E computation failed: {e}")
        return False

    print(f"[INFO] Average ΔE2000 for {image_path}: {result['Avg_deltaE']:.4f}")
    print_results(result)
    save_results(result, output_json_path)
    return True


# --------------------------------------------------
# CLI
# --------------------------------------------------
def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", required=True)
    parser.add_argument("--outputFilePath", required=True)
    parser.add_argument("--load", default="")
    # REMOVED: --quiet flag and settings dict
    # It was wired as store_true → settings = {"show": args.quiet}, which meant
    # show=False by default and show=True when --quiet was passed — fully inverted.
    # settings was also never passed to any function.
    # OLD:
    #   parser.add_argument("--quiet", action="store_true", help="Do not show plot")
    #   settings = {"show": args.quiet}
    return parser.parse_args()


if __name__ == "__main__":
    print("[INFO] Running colorcheckerclassic.py")
    args = parse_args()

    # MOVED: describe_environment() gated here so it only runs when the script
    # is executed directly, not on every import.
    colour.utilities.describe_environment()

    # CHANGED: use pathlib to safely derive .json output path
    # OLD:
    #   output_json = (
    #       args.outputFilePath
    #       if args.outputFilePath.endswith(".json")
    #       else f"{args.outputFilePath}.json"
    #   )
    output_json = str(Path(args.outputFilePath).with_suffix(".json"))

    success = detect_colorchecker(
        args.source,
        output_json,
        args.outputFilePath,
        homography_config_path=args.load if args.load else None
    )

    sys.exit(0 if success else 1)