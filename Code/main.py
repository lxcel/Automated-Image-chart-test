import os, sys

SEL_GEN_FOLDER = "1"
SEL_GET_SCORE = "2"
SEL_EXIT = "3"


def get_tenderer_input_folder():
    tenderer_input_folder = os.path.join(os.getcwd(), "../Data")
    if not os.path.exists(tenderer_input_folder):
        os.mkdir(tenderer_input_folder)
    cwd = os.getcwd()
    os.chdir(tenderer_input_folder)
    tenderer_input_folder = os.getcwd()
    os.chdir(cwd)
    return tenderer_input_folder


def generate_folder():
    output_dir = get_tenderer_input_folder()

    while True:
        tenderer = input("Enter tenderer name: ")
        if len(tenderer) > 0:
            break
        else:
            print("Invalid Tenderer name, please try again")

    arguments = f"--outputPath {output_dir} --tenderer {tenderer}"
    os.system(f"python ssmp_create_directory.py {arguments}")

    print(f"\n[{tenderer}] folder created in {output_dir}")


def score_images():
    tenderers = os.listdir(get_tenderer_input_folder())
    if len(tenderers) < 1:
        print(
            f"No Tenderers found. Please add Tenderer"
            "s package into [Data] folder and try again."
        )
    else:
        os.system(f"python score_input.py")
        print(
            "\nScores for all Tenderers generated, please find them in [Results] folder"
        )


def get_menu_selection():
    print("\n\nPlease selection an option below:")
    print(" 1. Generate folder for Tenderer")
    print(" 2. Score images from Tenderer")
    print(" 3. Exit\n")

    return input("Option (1/2/3): ")


if __name__ == "__main__":
    while True:
        selection = get_menu_selection()

        if selection == SEL_GEN_FOLDER:
            generate_folder()
        elif selection == SEL_GET_SCORE:
            score_images()
        elif selection == SEL_EXIT:
            break
        else:
            print("Unrecognised command, please try again")
