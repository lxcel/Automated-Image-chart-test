# ColorChecker Processing Pipeline

A Python-based **ColorChecker measurement** with optional **homography-based dewarping**.  
Designed for consistent image calibration and output at fixed resolution.

---

## Table of Contents

1. [Overview](#overview)  
2. [Features](#features)  
3. [Folder Structure Example](#folder-structure-example)  
4. [Configuration Files](#configuration-files)  
    - [homography.json](#homographyjson-example)  
    - [mapping.json](#mappingjson-example)  
5. [Installation](#installation)  
6. [Usage](#usage)  
7. [Pipeline Flow](#pipeline-flow)  
8. [Output](#output)  
9. [Notes and Best Practices](#notes-and-best-practices)  

---

## Overview

This repository contains scripts for processing images of ColorChecker charts.  
It supports:

- Optional **homography-based perspective correction**  
- Fixed output resolution for consistent measurement (**1200 × 800 pixels**)  
- Batch processing of multiple cameras and images  
- Easy integration with QA or research pipelines  

Ideal for **image calibration, quality assurance, and measurement automation**.

---

## Features

- Warp and dewarp images using homography points  
- Configurable output resolution  
- Maintains RGB values using **nearest neighbor interpolation**  
- Supports multiple cameras and images via mapping  
- JSON-based configuration for easy automation  

---

## Folder Structure Example
```
Colorchart-test/
│
├── data/
│ ├── Design_A/
│ │ └── Camera_1/
│ │ │ └── Config/
│ │ │ │ ├── homography.json
│ │ │ │ └── mapping.json
│ │ │ └── Sc1.png
│ │ │ └── Sc2.png
│ └── Design_B/
│ │ └── Camera_2/
│ │ │ └── Config/
│ │ │ │ ├── homography.json
│ │ │ │ └── mapping.json
│ │ │ └── Sc1.png
│ │ │ └── Sc2.png
```
## Configuration Files
- `Config/` — contains JSON files for homography and mapping  
- `Sc*.png` — input ColorChecker images  

---

## Configuration Files

### `homography.json` Example

To modify use_homography and homography_pts
```json
{
  "_comment": "Homography points in clockwise starting from top-left, top-right, bottom-right, bottom-left",
  "use_homography": false,
  "homography_pts": [
    [401, 422],
    [1897, 403],
    [1743, 1267],
    [599, 1254]
  ],
  "homography_output_size": [1200, 800]
```
#### Fields explained:

use_homography: true to apply perspective dewarping, false to skip

homography_pts: Four points clockwise starting from top-left

homography_output_size: [width, height] in pixels of the output image
}

### `mapping.json` Example
```
{
  "camera1": {
    "sc1": "homography.json",
    "sc2": "homography.json",
    "sc3": "homography.json",
    "sc4": "homography.json",
    "sc5": "homography.json",
    "sc6": "homography.json"
  }
}
```

#### Explanation:

Maps camera names to individual images

Each image points to a homography configuration file

Enables batch processing and camera-specific settings

## Installation
Installation

#### Clone the repository:

`git clone <repository_url>`
`cd Automated-Image-Chart-test`


#### Create a Python virtual environment:

`python -m venv env`
`source env/bin/activate`   # Linux/macOS
`env\Scripts\activate`      # Windows

#### Install dependencies:

`pip install -r requirements.txt`
or if using conda
`conda env create -f environment.yaml`
Conda will create an environment with the name: colortest

#### Activate your Python environment

## Usage 
#### Run the main script:

`python main.py`

#### Select:

Option 2 — Score input

## Pipeline Flow

1. main.py calls the score_input function

2. score_input runs the measurement script

3. The measurement script uses the ColorChecker Classic processing module

4. Images are optionally dewarped using homography settings

5. Result image saved in the results folder

## Output

Images are warped to 1200 × 800 pixels if homography is applied

Maintains RGB values with nearest neighbor interpolation

Outputs are ready for metric measurement and QA analysis

## Notes and Best Practices

Homography is optional but recommended for accurate alignment

Coordinates in homography.json must be clockwise starting from top-left

Ensure the Config folder exists for each image set

Multiple images can share the same homography via mapping.json

Incorrect coordinates will produce distorted output
