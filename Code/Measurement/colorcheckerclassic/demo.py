import cv2
import numpy as np
import os
import colour
import argparse
import json
from colour_checker_detection import (
    SETTINGS_SEGMENTATION_COLORCHECKER_CLASSIC,
    detect_colour_checkers_segmentation,
)

colour.plotting.colour_style()

D65 = colour.CCS_ILLUMINANTS["CIE 1931 2 Degree Standard Observer"]["D65"]
REFERENCE_COLOUR_CHECKER = colour.CCS_COLOURCHECKERS[
    "ColorChecker24 - After November 2014"
]


# --------------------------------------------------
# Helpers
# --------------------------------------------------
def apply_homography(img, pts, output_size=(1200, 800)):
    w, h = output_size
    # FIXED: use w-1/h-1 for corner coordinates so all corners stay in bounds
    # OLD: dst = np.array([[0,0],[w,0],[w,h],[0,h]], dtype=np.float32)
    dst = np.array(
        [[0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1]], dtype=np.float32
    )
    # CHANGED: switched from getPerspectiveTransform to findHomography to match
    # main file and handle more than 4 point correspondences if needed
    # OLD: M = cv2.getPerspectiveTransform(pts, dst)
    H, _ = cv2.findHomography(pts, dst)

    # FIXED: warp float image directly instead of converting to uint8 first.
    # Converting to uint8 before warping and back after introduces quantisation
    # error (~0.4% per channel) that affects colour accuracy.
    # OLD:
    #   img_uint8 = (np.clip(img, 0, 1) * 255).astype(np.uint8)
    #   warped = cv2.warpPerspective(img_uint8, M, (w, h))
    #   return warped.astype(np.float32) / 255.0
    return cv2.warpPerspective(img, H, (w, h))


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


# --------------------------------------------------
# CLI
# --------------------------------------------------
def parse_args():
    # REMOVED: --quiet flag entirely — plot should always be shown
    # REMOVED: settings = {"show": args.quiet} — was inverted (store_false meant
    # show=True when absent, show=False when --quiet passed) and never correctly
    # wired to the plot call anyway.
    # OLD:
    #   parser.add_argument("--quiet", action="store_false")
    #   settings = {"show": args.quiet}
    parser = argparse.ArgumentParser(description="ColorCheckerClassic24 Visualiser")
    parser.add_argument("--source", type=str, default="input/colour_scenario_1.png")
    parser.add_argument(
        "--outputFilePath", type=str, default="output/result_colour_scenario_1"
    )
    parser.add_argument("--load", type=str, default=None)
    return parser.parse_args()


# --------------------------------------------------
# Main
# --------------------------------------------------

# CHANGED: all script logic moved into main() so this file can be safely
# imported without triggering the full pipeline.
# OLD: everything below ran at module level starting from args = parse_args_and_config()
def main():
    args = parse_args()

    colour.utilities.describe_environment()

    # -----------------------------
    # Read image and strip alpha
    # -----------------------------
    # FIXED: removed colour.cctf_decoding() wrapper that was applied on top of
    # colour.read_image(). colour.read_image() already returns linear float values,
    # so applying cctf_decoding a second time was double-decoding the image,
    # darkening it and corrupting all colour values.
    # Now matches colorcheckerclassic.py exactly.
    # OLD: image = colour.cctf_decoding(colour.io.read_image(args.source))
    image = colour.read_image(args.source)
    if image.ndim == 3 and image.shape[2] == 4:
        image = image[:, :, :3]

    # -----------------------------
    # Load homography config
    # -----------------------------
    use_homography = False
    homography_pts = None
    homography_size = (1200, 800)

    if args.load and os.path.exists(args.load):
        try:
            with open(args.load, "r") as f:
                cfg = json.load(f)
        except json.JSONDecodeError as e:
            print(f"[ERROR] Failed to parse homography config: {e}")
            return
        use_homography = bool(cfg.get("use_homography", False))
        if use_homography:
            homography_pts = np.array(cfg["homography_pts"], dtype=np.float32)
            homography_size = tuple(cfg.get("homography_output_size", (1200, 800)))

    # -----------------------------
    # Step 1: Try detection on original unmodified image
    # -----------------------------
    # CHANGED: removed preprocessing fallback loop (CLAHE, gamma, histogram stretch)
    # which altered pixel values before swatch sampling and was inconsistent with
    # the updated colorcheckerclassic.py. Detection now runs once on the raw image.
    # OLD:
    #   strategy_names = ["original", "CLAHE", "gamma_1.5", "histogram_stretch"]
    #   def preprocess_candidates(img): ...
    #   for candidate, name in zip(preprocess_candidates(...), strategy_names): ...
    print("[INFO] Attempting detection on original image...")
    data = detect_colour_checkers_segmentation(image, additional_data=True)

    if data:
        print(f"[SUCCESS] Detected {len(data)} colour checker(s) on original image.")
        swatch_colours = data[0].swatch_colours

    # -----------------------------
    # Step 2: Homography fallback if detection failed
    # -----------------------------
    else:
        print("[WARN] Detection failed on original image.")
        if not use_homography:
            print(
                "[ERROR] No homography config available. "
                "Set use_homography in your config so the checker fills the frame."
            )
            return
        print("[INFO] Applying homography and sampling swatches from rectified image.")
        detection_image = apply_homography(image, homography_pts, homography_size)
        swatch_colours = extract_swatches_from_dewarped(detection_image)

    # -----------------------------
    # Compare against reference and save
    # -----------------------------
    # FIXED: white swatches were caused by passing gamma-encoded sRGB values
    # directly into RGB_to_XYZ, which expects linear light. This made all
    # mid-tone colours appear far too bright, pushing xyY toward white.
    # colour.read_image() returns encoded sRGB, so swatch_colours must be
    # linearised first with cctf_decoding before the XYZ conversion.
    # Note: cctf_decoding is intentionally applied here on swatch values only,
    # NOT on the full image at read time (which would corrupt detection).
    # OLD: swatches_xyY = colour.XYZ_to_xyY(colour.RGB_to_XYZ(swatch_colours, "sRGB", D65))
    swatch_colours_linear = colour.cctf_decoding(np.clip(swatch_colours, 0, 1))
    swatches_xyY = colour.XYZ_to_xyY(colour.RGB_to_XYZ(swatch_colours_linear, "sRGB", D65))

    colour_checker = colour.characterisation.ColourChecker(
        os.path.basename(args.source),
        dict(zip(REFERENCE_COLOUR_CHECKER.data.keys(), swatches_xyY)),
        D65,
        REFERENCE_COLOUR_CHECKER.rows,
        REFERENCE_COLOUR_CHECKER.columns,
    )

    # CHANGED: pass show=False to suppress the interactive plt.show() call
    # inside plot_multi_colour_checkers. The figure is saved to disk instead.
    # OLD: figure, axes = colour.plotting.plot_multi_colour_checkers(
    #          [REFERENCE_COLOUR_CHECKER, colour_checker]
    #      )
    figure, axes = colour.plotting.plot_multi_colour_checkers(
        [REFERENCE_COLOUR_CHECKER, colour_checker], show=False
    )

    figure.savefig(f"{args.outputFilePath}.png")
    print(f"[INFO] Output saved to {args.outputFilePath}.png")


if __name__ == "__main__":
    main()