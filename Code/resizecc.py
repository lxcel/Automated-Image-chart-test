from PIL import Image
import os

def shrink_and_pad(image_path, output_path):
    """Shrink image by 10% and pad with black to restore original size."""
    img = Image.open(image_path)
    orig_w, orig_h = img.size

    # Compute new size (90% of original)
    new_w = int(orig_w * 0.9)
    new_h = int(orig_h * 0.9)

    # Resize the image
    img_resized = img.resize((new_w, new_h), Image.LANCZOS)

    # Create new black background image (same size as original)
    new_img = Image.new("RGB", (orig_w, orig_h), (0, 0, 0))

    # Compute top-left corner to paste resized image centered
    left = (orig_w - new_w) // 2
    top = (orig_h - new_h) // 2

    new_img.paste(img_resized, (left, top))

    # Save result
    new_img.save(output_path)
    print(f"Processed: {image_path} → {output_path}")

def process_directory(input_dir, output_dir):
    """Recursively process all images in a folder and save with new filenames."""
    extensions = {".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".gif"}

    for dirpath, _, filenames in os.walk(input_dir):
        for filename in filenames:
            file_path = os.path.join(dirpath, filename)

            # Check file extension
            name, ext = os.path.splitext(filename)
            if ext.lower() in extensions:
                # Create matching subfolder inside output_dir
                relative_path = os.path.relpath(dirpath, input_dir)
                target_folder = os.path.join(output_dir, relative_path)
                os.makedirs(target_folder, exist_ok=True)

                # New filename with "_padded" suffix
                new_filename = f"{name}_padded{ext}"
                output_path = os.path.join(target_folder, new_filename)

                shrink_and_pad(file_path, output_path)

# Example usage
input_folder = "/home/lx/Desktop/ssmp_tests/automated_image_testing/Data/Axis/Package_1/Design_B/Outdoor"
output_folder = "/home/lx/Desktop/ssmp_tests/automated_image_testing/Data/Axis/Package_1/Design_B/Outdoor"
process_directory(input_folder, output_folder)
