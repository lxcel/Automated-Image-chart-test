import os
import sys
import argparse
import json

STATION_ID = "Station_2"  # Colour Checker Station


def main():
    parser = argparse.ArgumentParser(description="Run Colour Checker Measurement")
    parser.add_argument("--source", type=str, required=True)
    parser.add_argument("--outputPath", type=str, required=True)
    parser.add_argument("--outputFilename", type=str, required=True)
    parser.add_argument(
        "--load", type=str, default="", help="optional config file (homography, etc.)"
    )
    args = parser.parse_args()

    # --------------------------------------------------
    # Station filtering
    # --------------------------------------------------
    station_dir = os.path.basename(os.path.dirname(args.source))
    if station_dir != STATION_ID:
        print(f"[INFO] Skipping {args.source} (station={station_dir})")
        sys.exit(0)

    # --------------------------------------------------
    # Respect use_homography flag if config exists
    # --------------------------------------------------
    # if args.load and os.path.exists(args.load):
    #     with open(args.load) as f:
    #         homography_cfg = json.load(f)
    #     if not homography_cfg.get("use_homography", False):
    #         print(f"[INFO] Homography disabled by config: {args.load}")
    #         args.load = ""
    if args.load and os.path.exists(args.load):
        try:
            with open(args.load) as f:
                homography_cfg = json.load(f)
            if not homography_cfg.get("use_homography", False):
                print(f"[INFO] Homography disabled by config: {args.load}")
                args.load = ""
        except json.JSONDecodeError as e:
            print(f"[ERROR] Failed to parse config file '{args.load}': {e}")
            sys.exit(1)
    # --------------------------------------------------
    # Build arguments for colorcheckerclassic.py
    # --------------------------------------------------
    output_base = os.path.join(args.outputPath, args.outputFilename)
    arguments = f'--source "{args.source}" --outputFilePath "{output_base}"'
    if args.load:
        arguments += f' --load "{args.load}"'

    # --------------------------------------------------
    # Run ColorChecker
    # --------------------------------------------------
    print(f"[INFO] Running ColorChecker with args: {arguments}")
    status = os.system(f"python colorcheckerclassic.py {arguments}")

    if status == 0:
        os.system(f"python demo.py {arguments} ")
    else:
        print("[ERROR] ColorChecker failed")

    sys.exit(0 if status == 0 else 1)


if __name__ == "__main__":
    main()
