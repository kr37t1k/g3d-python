# G3D Python Model Loader

A full-featured 3D model loader and viewer for Python using pygame and OpenGL. Supports both glTF and OBJ formats with an interactive GUI.

## Features

- ✅ Load glTF models (both .gltf and .glb formats)
- ✅ Load OBJ models with normals and texture coordinates
- ✅ Interactive 3D viewer with mouse controls
- ✅ Keyboard shortcuts for navigation
- ✅ File dialog for model loading
- ✅ Lighting and material support
- ✅ Indexed geometry rendering
- ✅ Support for vertex attributes (positions, normals, UVs)

## Controls

- **Mouse Drag**: Rotate the model
- **Mouse Wheel**: Zoom in/out
- **L Key**: Load a new model file
- **R Key**: Reset view (rotation and zoom)
- **ESC**: Quit the application

## Installation

```bash
pip install -r requirements.txt
```

## Usage

```bash
python g3d_model_loader.py
```

The application starts with a default cube. Press 'L' to load your own 3D models.

## Supported Formats

- **glTF**: .gltf files (text-based format)
- **OBJ**: .obj files (Wavefront OBJ format)

## Architecture

The project is organized into:

- `G3DModelLoader`: Handles parsing and loading of 3D models
- `G3DRenderer`: Manages OpenGL rendering and GUI interaction
- `ShapeGenerator`: Utility for creating basic geometric shapes
- GUI with file dialog support using tkinter

## Requirements

- Python 3.7+
- pygame
- PyOpenGL
- PyOpenGL_accelerate
- numpy
- tkinter (usually included with Python)

## Example Usage

```python
from g3d_model_loader import G3DRenderer

# Create renderer
renderer = G3DRenderer(1024, 768)

# Load a model
renderer.load_model('path/to/your/model.gltf')  # or .obj

# Run the viewer
renderer.run()
```

## Limitations

- Currently supports only basic PBR materials from glTF
- No texture image loading (only vertex attributes)
- Requires a display environment (X11, Wayland, etc.)
