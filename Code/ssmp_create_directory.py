#!/usr/bin/env python
# coding: utf-8

import os
import re
import argparse

Package_cat = ['Package_1', 'Package_2']
Design_cat = ['Design_A', 'Design_B']
Venue = ['Indoor', 'Outdoor']
# Camera 1:dome, 2 bullet, 3 ptz, 3a multisensor
Camera_type = ['Camera_1', 'Camera_2', 'Camera_3', 'Camera_3a']
Camera_set = ['Camera_1', 'Camera_2', 'Camera_3', 'Camera_3a']
# VA_cat = ['FR', 'PA', 'ANPR_VMMCR', 'Image_Search', 'Event']
Stations = ['Station_2']

def create_folder(folder_path):
    if not os.path.exists(folder_path):
        os.mkdir(folder_path)
    return folder_path

#Remove package and venue
def create_folder_struct(output, tenderer):
    create_folder(output)
    base_dir = create_folder(os.path.join(output, tenderer))
    
    for design in Design_cat:
        create_folder(os.path.join(base_dir, design))
        
        for camera in Camera_type:
            create_folder(os.path.join(base_dir, design, camera))
                
        for camera in Camera_set:
            create_folder(os.path.join(base_dir, design, camera))
            
            for stations in Stations:
                create_folder(os.path.join(base_dir, design, camera, stations))
                
        # for VA in VA_cat:
        #     create_folder(os.path.join(base_dir, design, 'VA', VA))

# def create_folder_struct(output, tenderer):
#     create_folder(output)
#     base_dir = create_folder(os.path.join(output, tenderer))
    
#     for package in Package_cat:
#         create_folder(os.path.join(base_dir, package))

#         for design in Design_cat:
#             create_folder(os.path.join(base_dir, package, design))
            
#             for venue in Venue:
#                 create_folder(os.path.join(base_dir, package, design, venue))
			    
#                 for camera in Camera_type:
#                     create_folder(os.path.join(base_dir, package, design, venue, camera))
						
#                 for camera in Camera_set:
#                     create_folder(os.path.join(base_dir, package, design, venue, camera))
    				
#                     for stations in Stations:
#                         create_folder(os.path.join(base_dir, package, design, venue, camera, stations))
						
#                 for VA in VA_cat:
#                     create_folder(os.path.join(base_dir, package, design, venue, 'VA', VA))

def main():
    parser = argparse.ArgumentParser(description='')
    parser.add_argument('--outputPath', type=str, default='output', help='folder where folder structure should be created')
    parser.add_argument('-t', '--tenderer', type=str, default='sample_tenderer', help='filename of generated results file')
    args=parser.parse_args()
    
    create_folder_struct(args.outputPath, args.tenderer)

if __name__ == "__main__":
    main()
