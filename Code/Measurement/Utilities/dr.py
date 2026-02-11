from PIL import Image
import os, sys
import numpy as np
import visualizer as vis

REF_RESOLUTION_WIDTH = 1920
REF_RESOLUTION_HEIGHT = 1080

def check_roi_resolution(rois, image_width, image_height):
    if (image_width != REF_RESOLUTION_WIDTH or image_height != REF_RESOLUTION_HEIGHT):
        width_factor = image_width / REF_RESOLUTION_WIDTH
        height_factor = image_height / REF_RESOLUTION_HEIGHT
        print(f'Image is {width_factor} times of referenced width({REF_RESOLUTION_WIDTH}), {height_factor} times of referenced height({REF_RESOLUTION_HEIGHT})')
        #print(f'Before applying factor: {rois}')
        rois = [[int(point[0] * height_factor), 
                int(point[1] * height_factor), 
                int(point[2] * width_factor), 
                int(point[3] * width_factor)] 
            for point in rois]
        #print(f'After applying factor: {rois}')
    return np.array(rois)

def reorder_points_for_crop(y1y2x1x2):
    return [y1y2x1x2[2], y1y2x1x2[0], y1y2x1x2[3], y1y2x1x2[1]]

def get_grayscale_image(image_path):
    try:
        image = Image.open(image_path)
        if image.mode != 'L':
            image = image.convert('L')  # Convert to grayscale if not already
        return image
    except Exception as e:
        return None

def get_pixel_values(image):
    try:
        return list(image.getdata())
    except Exception as e:
        return None
        
def get_pixel_values_in_area(image, area):
    aoi = image.crop(area)
    return get_pixel_values(aoi)

def calculate_dynamic_range(image_path):
    try:
        image = Image.open(image_path)
        if image.mode != 'L':
            image = image.convert('L')  # Convert to grayscale if not already

        pixel_values = list(image.getdata())
        min_intensity = min(pixel_values)
        max_intensity = max(pixel_values)
        dynamic_range = max_intensity - min_intensity
        
        print(pixel_values)

        return dynamic_range
    except Exception as e:
        return None

def process_images_in_folder(folder_path):
    dynamic_ranges = {}
    for filename in os.listdir(folder_path):
        if filename.lower().endswith('.jpg') or filename.lower().endswith('.png'):
            image_path = os.path.join(folder_path, filename)
            dynamic_range = calculate_dynamic_range(image_path)
            if dynamic_range is not None:
                dynamic_ranges[filename] = dynamic_range

    return dynamic_ranges

def count_distinct_values(values):
    return len(set(values))

def average(values):
    average = 0
    for value in values:
        average = average + value
    return average // len(values)

def calculate_dr(source, resultPath, config):
    image = get_grayscale_image(source)
    width, height = image.size
    
    roi_width = config['sample-area-width'] // 2
    roi_height = config['sample-area-height'] // 2
    
    rois = [[point[1] - roi_height, point[1] + roi_height, point[0] - roi_width, point[0] + roi_width] for point in config['sample-points']]
    rois = check_roi_resolution(rois, width, height)
    
    roi_values = [get_pixel_values_in_area(image, reorder_points_for_crop(roi)) for roi in rois]
    roi_average_values = [average(valueset) for valueset in roi_values]
    
    max_value = max(roi_average_values)
    min_value = min(roi_average_values)
    dynamic_range = max_value - min_value
    distinctValuesCount = count_distinct_values(roi_average_values)
    
    roi_label_arr = [f'ROI #{index + 1}' for index in range(len(roi_average_values))]
    results_arr = [['Dynamic Range', 'No. of Distinct Values', 'Max', 'Min'] + roi_label_arr]
    results_arr = results_arr + [[dynamic_range, distinctValuesCount, max_value, min_value] + roi_average_values ]
    print(results_arr)
    
    vis.visualize_rois(source, rois, "Dynamic Range: Selected regions", resultPath)
    
    if not resultPath == '':
        np.savetxt(f'{resultPath}.csv', results_arr, delimiter = ',', fmt='%s')
    
if __name__ == "__main__":
    folder_path = "input"  # Replace with the path to your folder
    dynamic_ranges = process_images_in_folder(folder_path)

    if dynamic_ranges:
        for filename, dynamic_range in dynamic_ranges.items():
            print(f"{filename}: Dynamic Range = {dynamic_range}")
    else:
        print("No JPG files found in the folder or an error occurred.")
