import argparse
import numpy as np
import cv2
import colour
import json
import os
import sys
from pathlib import Path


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
    # Warp float image directly to avoid uint8 quantisation error
    return cv2.warpPerspective(image, H, (w, h))


def load_homography_config(path):
    """
    Reads homography config JSON.
    Returns (pts, out_size) or raises ValueError on bad input.

    Expected JSON format:
    {
        "use_homography": true,
        "homography_pts": [
            [x0, y0],   <- top-left
            [x1, y1],   <- top-right
            [x2, y2],   <- bottom-right
            [x3, y3]    <- bottom-left
        ],
        "homography_output_size": [1200, 800]
    }
    """
    if not os.path.exists(path):
        raise ValueError(f"Config file not found: {path}")
    try:
        with open(path) as f:
            cfg = json.load(f)
    except json.JSONDecodeError as e:
        raise ValueError(f"Failed to parse config: {e}") from e

    if not cfg.get("use_homography", False):
        raise ValueError(
            "'use_homography' is false or missing in config. "
            "Set it to true to dewarp."
        )
    if "homography_pts" not in cfg:
        raise ValueError("'homography_pts' missing from config.")
    if len(cfg["homography_pts"]) != 4:
        raise ValueError(
            f"'homography_pts' must have exactly 4 points, "
            f"got {len(cfg['homography_pts'])}."
        )

    pts = np.array(cfg["homography_pts"], dtype=np.float32)
    out_size = tuple(cfg.get("homography_output_size", (1200, 800)))
    return pts, out_size


def parse_args():
    parser = argparse.ArgumentParser(
        description="Dewarp an image using a homography config."
    )
    parser.add_argument(
        "--source",
        required=True,
        help="Path to the input image."
    )
    parser.add_argument(
        "--load",
        required=True,
        help="Path to the homography config JSON file."
    )
    parser.add_argument(
        "--outputFilePath",
        required=True,
        help="Output path for the dewarped image (e.g. output/dewarped.png)."
    )
    return parser.parse_args()


def main():
    args = parse_args()

    # -----------------------------
    # Validate input image
    # -----------------------------
    if not os.path.exists(args.source):
        print(f"[ERROR] Image not found: {args.source}")
        sys.exit(1)

    # -----------------------------
    # Load image
    # -----------------------------
    # colour.read_image returns a float32 image in [0, 1].
    # Kept consistent with colorcheckerclassic.py — no cctf_decoding applied
    # here as we are only doing a spatial warp, not colour processing.
    image = colour.read_image(args.source)
    if image.ndim == 3 and image.shape[2] == 4:
        print("[INFO] Alpha channel detected, stripping to RGB.")
        image = image[:, :, :3]
    print(
        f"[INFO] Loaded image: {args.source} | "
        f"shape: {image.shape} | "
        f"range: [{image.min():.3f}, {image.max():.3f}]"
    )

    # -----------------------------
    # Load homography config
    # -----------------------------
    try:
        pts, out_size = load_homography_config(args.load)
    except ValueError as e:
        print(f"[ERROR] {e}")
        sys.exit(1)

    print(f"[INFO] Homography points:\n{pts}")
    print(f"[INFO] Output size: {out_size}")

    # -----------------------------
    # Apply homography
    # -----------------------------
    dewarped = apply_homography(image, pts, out_size)
    print(f"[INFO] Dewarped image shape: {dewarped.shape}")

    # -----------------------------
    # Save output
    # -----------------------------
    # Derive output path — force .png extension to avoid lossy compression
    # altering pixel values if a different extension is passed.
    output_path = Path(args.outputFilePath).with_suffix(".png")
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # colour.write_image expects float32 in [0, 1]
    colour.write_image(np.clip(dewarped, 0, 1), str(output_path))
    print(f"[INFO] Dewarped image saved to: {output_path}")


if __name__ == "__main__":
    main()