import cv2
import numpy as np


def warp_resize_pad(image_path, coords, output_path):
    """
    Warp perspective from 4 points, shrink by 25%, and pad with black
    while preserving RGB values (nearest neighbor).

    Args:
        image_path (str): Path to input image.
        coords (list of tuples): Four (x, y) points in order:
                                 top-left, top-right, bottom-left, bottom-right.
        output_path (str): Path to save final image (use .png to avoid loss).
    """
    # Load image
    img = cv2.imread(image_path)
    if img is None:
        raise ValueError("Image not found or invalid path")

    # Source points (float32)
    pts_src = np.array(coords, dtype="float32")

    # Compute width & height of destination rectangle
    width_top = np.linalg.norm(pts_src[1] - pts_src[0])
    width_bottom = np.linalg.norm(pts_src[3] - pts_src[2])
    max_width = int(max(width_top, width_bottom))

    height_left = np.linalg.norm(pts_src[2] - pts_src[0])
    height_right = np.linalg.norm(pts_src[3] - pts_src[1])
    max_height = int(max(height_left, height_right))

    # Destination rectangle points
    pts_dst = np.array(
        [
            [0, 0],
            [max_width - 1, 0],
            [0, max_height - 1],
            [max_width - 1, max_height - 1],
        ],
        dtype="float32",
    )

    # Compute perspective transform
    matrix = cv2.getPerspectiveTransform(pts_src, pts_dst)

    # Warp image (nearest neighbor to preserve RGB values)
    warped = cv2.warpPerspective(
        img, matrix, (max_width, max_height), flags=cv2.INTER_NEAREST
    )

    # --- Step 2: Shrink by 25% ---
    new_w = int(max_width * 0.70)
    new_h = int(max_height * 0.70)
    resized = cv2.resize(warped, (new_w, new_h), interpolation=cv2.INTER_NEAREST)

    # --- Step 3: Pad back to original size ---
    padded = np.zeros_like(warped)  # black background
    y_off = (max_height - new_h) // 2
    x_off = (max_width - new_w) // 2
    padded[y_off : y_off + new_h, x_off : x_off + new_w] = resized

    # Save as PNG (lossless, preserves RGB values)
    cv2.imwrite(output_path, padded)
    print(f"Saved final image → {output_path}")


# Example usage:
coords = [[900, 464], [1855, 528], [966, 953], [1688, 975]]  # (x,y) points
warp_resize_pad(
    "/home/lx/Desktop/colorcheck_test/Data/HANWHA/Design_B/Camera_3a/Station_2/SC4.png",
    coords,
    "sc4_output.png",
)
