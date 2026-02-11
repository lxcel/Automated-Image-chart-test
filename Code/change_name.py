import os

# Change this to your target directory
root_dir = "/home/lx/Desktop/ssmp_tests/automated_image_testing/Data/Axis/Package_1/Design_B/Outdoor/"


for dirpath, dirnames, filenames in os.walk(root_dir):
    for filename in filenames:
        old_path = os.path.join(dirpath, filename)

        # Split name and extension
        name, ext = os.path.splitext(filename)

        # Only rename if there's an underscore in the name
        if "_" in name:
            new_name = name.split("_")[0] + ext
            new_path = os.path.join(dirpath, new_name)

            # Avoid overwriting existing files
            counter = 1
            while os.path.exists(new_path):
                new_name = f"{name.split('_')[0]}_{counter}{ext}"
                new_path = os.path.join(dirpath, new_name)
                counter += 1

            os.rename(old_path, new_path)
            print(f"Renamed: {old_path} → {new_path}")