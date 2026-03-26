import os
import sys
import json

# ------------------------------------------------------------------
# Defaults
# ------------------------------------------------------------------

DEFAULT_MAPPING = {}  # no config by default
VALID_EXTS = (".jpg", ".jpeg", ".png", ".bmp", ".tiff")


def getAbbreviation(word: str) -> str:
    """
    Example:
      Design_ABC -> DABC
      camera1    -> c1
    """
    if "_" in word:
        return word[0] + word[word.rindex("_") + 1 :]
    return word


def normalize_camera(name: str) -> str:
    # Camera_1 → camera1
    return name.lower().replace("_", "")


# ------------------------------------------------------------------
# Measurement runner
# ------------------------------------------------------------------


# def runMeasurementTools(input_file, output_dir, output_filename, config_filepath=""):
#     cwd = os.getcwd()
#     measurementPath = os.path.join(cwd, "Measurement")

#     arguments = (
#         f"--source {input_file} "
#         f"--outputPath {output_dir} "
#         f"--outputFilename {output_filename}"
#     )

#     if config_filepath:
#         arguments += f" --load {config_filepath}"

#     for measurement in os.listdir(measurementPath):
#         measurement_dir = os.path.join(measurementPath, measurement)
#         if not os.path.isdir(measurement_dir):
#             continue

#         run_py = os.path.join(measurement_dir, "run.py")
#         if os.path.exists(run_py):
#             print(f"[INFO] Running run.py for {measurement}")
#             os.chdir(measurement_dir)
#             os.system(f"python run.py {arguments}")

#     os.chdir(cwd)


def runMeasurementTools(input_file, output_dir, output_filename, config_filepath=""):
    cwd = os.getcwd()
    measurementPath = os.path.join(cwd, "Measurement")

    arguments = (
        f'--source "{input_file}" '
        f'--outputPath "{output_dir}" '
        f'--outputFilename "{output_filename}"'
    )

    if config_filepath:
        arguments += f' --load "{config_filepath}"'

    for measurement in os.listdir(measurementPath):
        measurement_dir = os.path.join(measurementPath, measurement)
        if not os.path.isdir(measurement_dir):
            continue

        run_py = os.path.join(measurement_dir, "run.py")
        if os.path.exists(run_py):
            print(f"[INFO] Running run.py for {measurement}")
            os.chdir(measurement_dir)
            os.system(f"python run.py {arguments}")

    os.chdir(cwd)


# ------------------------------------------------------------------
# Config helpers
# ------------------------------------------------------------------


def load_json(filename):
    with open(filename, "r") as f:
        return json.load(f)


def load_config(json_file):
    if json_file and os.path.exists(json_file):
        print(f"[INFO] Loading configuration from {json_file}")
        return load_json(json_file)
    else:
        print("[INFO] No mapping.json found, using default (no config).")
        return DEFAULT_MAPPING


# ------------------------------------------------------------------
# Main traversal logic (NEW CONFIG MODEL)
# ------------------------------------------------------------------
def runTest(data_dir, result_dir):
    for vendor in os.listdir(data_dir):
        vendor_path = os.path.join(data_dir, vendor)
        if not os.path.isdir(vendor_path):
            continue

        vendorOutput = os.path.join(result_dir, vendor)
        os.makedirs(vendorOutput, exist_ok=True)

        for design in os.listdir(vendor_path):
            if not design.startswith("Design"):
                continue

            design_path = os.path.join(vendor_path, design)

            for camera in os.listdir(design_path):
                if not camera.startswith("Camera"):
                    continue

                camera_path = os.path.join(design_path, camera)
                if not os.path.isdir(camera_path):
                    continue

                camera_key = normalize_camera(camera)

                for station in os.listdir(camera_path):
                    station_path = os.path.join(camera_path, station)
                    if not os.path.isdir(station_path):
                        continue

                    # -------------------------------
                    # Load station-level mapping
                    # -------------------------------
                    config_dir = os.path.join(station_path, "Config")
                    mapping_file = os.path.join(config_dir, "mapping.json")
                    print("Mapping file path: ", mapping_file)
                    mapping = load_config(mapping_file)

                    # camera_mapping = mapping.get(camera_key, {})
                    # camera_key = normalize_camera(camera)  # → "camera3a"

                    # Normalize all mapping keys before lookup
                    camera_mapping = {
                        normalize_camera(k): v for k, v in mapping.items()
                    }.get(camera_key, {})
                    for file in os.listdir(station_path):
                        file_path = os.path.join(station_path, file)

                        if not os.path.isfile(file_path):
                            continue

                        if not file.lower().endswith(VALID_EXTS):
                            continue

                        scenario = file.rsplit(".", 1)[0]

                        # -------------------------------
                        # Resolve homography config
                        # -------------------------------
                        config = ""
                        config_name = camera_mapping.get(scenario, "")

                        if config_name:
                            config_path = os.path.join(config_dir, config_name)

                            if not os.path.exists(config_path):
                                print(
                                    f"[WARN] Missing homography file: {config_path} "
                                    f"(camera={camera_key}, scenario={scenario})"
                                )
                            else:
                                # READ homography JSON
                                homography_cfg = load_json(config_path)

                                # CHECK use_homography FLAG
                                if homography_cfg.get("use_homography", False):
                                    config = config_path
                                else:
                                    print(
                                        f"[INFO] Homography disabled by config "
                                        f"(camera={camera_key}, scenario={scenario})"
                                    )

                        outputFile = (
                            f"{getAbbreviation(design)}__"
                            f"{getAbbreviation(camera)}_"
                            # f"{getAbbreviation(station)}_"
                            f"{scenario}"
                        )

                        print(
                            ", ".join(
                                [
                                    file_path,
                                    vendorOutput,
                                    outputFile,
                                    config or "NO_CONFIG",
                                ]
                            )
                        )

                        runMeasurementTools(
                            file_path,
                            vendorOutput,
                            outputFile,
                            config,
                        )


# def runTest(data_dir, result_dir):
#     for vendor in os.listdir(data_dir):
#         vendor_path = os.path.join(data_dir, vendor)
#         if not os.path.isdir(vendor_path):
#             continue

#         vendorOutput = os.path.join(result_dir, vendor)
#         os.makedirs(vendorOutput, exist_ok=True)

#         for design in os.listdir(vendor_path):
#             if not design.startswith("Design"):
#                 continue

#             design_path = os.path.join(vendor_path, design)

#             for camera in os.listdir(design_path):
#                 if not camera.startswith("Camera"):
#                     continue

#                 camera_path = os.path.join(design_path, camera)
#                 if not os.path.isdir(camera_path):
#                     continue

#                 for station in os.listdir(camera_path):
#                     station_path = os.path.join(camera_path, station)
#                     if not os.path.isdir(station_path):
#                         continue

#                     # --------------------------------------------------
#                     # Load station-level mapping
#                     # --------------------------------------------------
#                     config_dir = os.path.join(station_path, "Config")
#                     mapping_file = os.path.join(config_dir, "mapping.json")
#                     mapping = load_config(mapping_file)

#                     camera_mapping = mapping.get(camera, {})

#                     for file in os.listdir(station_path):
#                         if not file.lower().endswith(VALID_EXTS):
#                             continue

#                         inputFilePath = os.path.join(station_path, file)
#                         if not os.path.isfile(inputFilePath):
#                             continue

#                         scenario = file.rsplit(".", 1)[0]

#                         # --------------------------------------------------
#                         # Resolve config
#                         # --------------------------------------------------
#                         config = ""
#                         config_name = camera_mapping.get(scenario, "")

#                         if config_name:
#                             config = os.path.join(config_dir, config_name)
#                             if not os.path.exists(config):
#                                 print(
#                                     f"[WARN] Missing config file: {config} "
#                                     f"(camera={camera}, scenario={scenario})"
#                                 )
#                                 config = ""

#                         outputFile = (
#                             f"{getAbbreviation(design)}__"
#                             f"{getAbbreviation(camera)}_"
#                             f"{getAbbreviation(station)}_"
#                             f"{scenario}"
#                         )

#                         print(
#                             ", ".join(
#                                 [
#                                     inputFilePath,
#                                     vendorOutput,
#                                     outputFile,
#                                     config or "NO_CONFIG",
#                                 ]
#                             )
#                         )

#                         runMeasurementTools(
#                             inputFilePath,
#                             vendorOutput,
#                             outputFile,
#                             config,
#                         )


# ------------------------------------------------------------------
# Entry point
# ------------------------------------------------------------------

if __name__ == "__main__":
    cwd = os.getcwd()

    os.chdir("../Data")
    data_dir = os.getcwd()

    if not os.path.exists("../Results"):
        os.mkdir("../Results")

    os.chdir("../Results")
    result_dir = os.getcwd()

    os.chdir(cwd)

    runTest(data_dir, result_dir)
