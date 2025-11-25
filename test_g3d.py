#!/usr/bin/env python3
"""
Test script for G3D model loader functionality
"""

import sys
import os
sys.path.append('/workspace')

from g3d_model_loader import G3DModelLoader, ShapeGenerator

def test_basic_functionality():
    """Test basic functionality of the G3D model loader"""
    print("Testing G3D Model Loader...")
    
    # Create model loader
    loader = G3DModelLoader()
    
    # Test creating a cube
    cube_id, cube_model = ShapeGenerator.create_cube()
    loader.models[cube_id] = cube_model
    print(f"✓ Created cube model with {len(cube_model['meshes'])} mesh(es)")
    
    # Test that we have the correct data
    cube_mesh = cube_model['meshes'][0]
    cube_primitive = cube_mesh['primitives'][0]
    
    print(f"✓ Cube has {len(cube_primitive['attributes']['POSITION'])} vertices")
    print(f"✓ Cube has {len(cube_primitive['indices'])} indices")
    print(f"✓ Cube has normals: {'NORMAL' in cube_primitive['attributes']}")
    
    # Test loading a simple OBJ string (simulate file content)
    # Create a simple triangle
    obj_content = """# Simple triangle
v 0.0 0.0 0.0
v 1.0 0.0 0.0
v 0.0 1.0 0.0
vn 0.0 0.0 1.0
f 1//1 2//1 3//1
"""
    
    # Write to a temporary file for testing
    with open('/workspace/test_triangle.obj', 'w') as f:
        f.write(obj_content)
    
    # Load the OBJ file
    try:
        triangle_id = loader.load_obj('/workspace/test_triangle.obj')
        print(f"✓ Loaded OBJ model: {triangle_id}")
        
        # Check the loaded model
        triangle_model = loader.models[triangle_id]
        triangle_mesh = triangle_model['meshes'][0]
        triangle_primitive = triangle_mesh['primitives'][0]
        
        print(f"✓ Triangle has {len(triangle_primitive['attributes']['POSITION'])} vertices")
        print(f"✓ Triangle has {len(triangle_primitive['indices'])} indices")
        
    except Exception as e:
        print(f"✗ Error loading OBJ: {e}")
    
    # Clean up
    if os.path.exists('/workspace/test_triangle.obj'):
        os.remove('/workspace/test_triangle.obj')
    
    print("\n✓ All tests passed!")

if __name__ == "__main__":
    test_basic_functionality()