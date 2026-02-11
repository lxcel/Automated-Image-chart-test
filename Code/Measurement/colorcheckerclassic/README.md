# Objective

Provide a means of evaluating color accuracy for the image output from camera

## Metric used - Delta E

ΔE - (Delta E, dE) The measure of change in visual perception of two given colors.

Theory link : [Delta E 101](http://zschuessler.github.io/DeltaE/learn/)

## Python library

_colour_ function [delta_E](https://colour.readthedocs.io/en/develop/generated/colour.delta_E.html) is being used to compute the difference in CIE L'a'b space

## Workflow

```python
# RUN
python colorcheckerclassic.py -i path/to/image.png

# Do note it only reads png, otherwise check out convert2png.py to do from jpg to png

```

## Folder structure

```
.
└── input
|   ├── dahua_color.png             # sample colorchecker image
|   ├── resize_iphone_.png          # sample colorchecker image
|   ├── resize_xm.png               # sample colorchecker image
└── output                          # churns out cropped images and result json
└── colorcheckerclassic.py          # main program
└── convert2png.py                  # convertor
└── README.md

```

## commands

```python
# runs with input/dahua_color.png
python colordelta.py

# runs with user input image
python colordelta.py -i input/color.png
```
