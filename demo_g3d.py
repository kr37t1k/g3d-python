#!/usr/bin/env python3
"""
Demonstration of G3D model loader with GUI
"""

import sys
import os
sys.path.append('/workspace')

from g3d_model_loader import G3DRenderer, ShapeGenerator

def main():
    print("G3D Model Viewer Demo")
    print("Controls:")
    print("- Mouse drag: Rotate model")
    print("- Mouse wheel: Zoom in/out")
    print("- L key: Load model from file")
    print("- R key: Reset view")
    print("- ESC: Quit")
    print()
    print("Note: This demo shows the code structure. In a GUI environment,")
    print("      you would see the 3D model viewer with the default cube.")
    print()
    print("The application supports:")
    print("✓ Loading glTF models")
    print("✓ Loading OBJ models") 
    print("✓ Interactive 3D viewing")
    print("✓ File dialog for model loading")
    print("✓ Keyboard and mouse controls")
    print()
    print("To run the full application, execute: python g3d_model_loader.py")
    print("NOTE: This requires a display environment (X11, Wayland, etc.)")

if __name__ == "__main__":
    main()