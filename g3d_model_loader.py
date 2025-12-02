"""
Stable 3D Model Loader and Renderer for glTF models using PyGame and OpenGL
"""

import pygame
import OpenGL
from OpenGL.GL import *
from OpenGL.GLU import *
import numpy as np
import json
import base64
import struct
from enum import IntEnum
import os


class AccessorType(IntEnum):
    SCALAR = 0
    VEC2 = 1
    VEC3 = 2
    VEC4 = 3
    MAT2 = 4
    MAT3 = 5
    MAT4 = 6


class ComponentType(IntEnum):
    BYTE = 5120
    UNSIGNED_BYTE = 5121
    SHORT = 5122
    UNSIGNED_SHORT = 5123
    UNSIGNED_INT = 5125
    FLOAT = 5126


class PrimitiveMode(IntEnum):
    POINTS = 0
    LINES = 1
    LINE_LOOP = 2
    LINE_STRIP = 3
    TRIANGLES = 4
    TRIANGLE_STRIP = 5
    TRIANGLE_FAN = 6


class G3DModelLoader:
    def __init__(self):
        self.gl_buffers = {}
        self.vertex_arrays = {}
        self.models = {}
        self.textures = {}
        self.programs = {}
        
    def load_gltf(self, filepath):
        """Load a glTF model from file"""
        with open(filepath, 'r') as f:
            gltf_data = json.load(f)
        
        # Load binary data if needed
        binary_data = None
        if 'buffers' in gltf_data:
            buffer_info = gltf_data['buffers'][0]
            if 'uri' in buffer_info:
                if buffer_info['uri'].startswith('data:application/octet-stream;base64,'):
                    # Embedded buffer
                    base64_data = buffer_info['uri'].split(',')[1]
                    binary_data = base64.b64decode(base64_data)
                else:
                    # External buffer
                    buffer_path = os.path.join(os.path.dirname(filepath), buffer_info['uri'])
                    with open(buffer_path, 'rb') as f:
                        binary_data = f.read()
        
        model_id = os.path.basename(filepath).replace('.gltf', '')
        model = self._parse_gltf(gltf_data, binary_data, model_id)
        self.models[model_id] = model
        return model_id
    
    def _parse_gltf(self, gltf_data, binary_data, model_id):
        """Parse glTF data and create OpenGL objects"""
        model = {
            'meshes': [],
            'nodes': [],
            'scenes': [],
            'materials': [],
            'textures': [],
            'accessors': gltf_data.get('accessors', []),
            'buffer_views': gltf_data.get('bufferViews', []),
            'buffers': gltf_data.get('buffers', []),
            'binary_data': binary_data
        }
        
        # Parse materials
        if 'materials' in gltf_data:
            for mat_data in gltf_data['materials']:
                material = self._parse_material(mat_data)
                model['materials'].append(material)
        
        # Parse meshes
        if 'meshes' in gltf_data:
            for mesh_data in gltf_data['meshes']:
                mesh = self._parse_mesh(mesh_data, gltf_data, binary_data)
                model['meshes'].append(mesh)
        
        # Parse nodes
        if 'nodes' in gltf_data:
            for node_data in gltf_data['nodes']:
                node = self._parse_node(node_data)
                model['nodes'].append(node)
        
        # Parse scenes
        if 'scenes' in gltf_data:
            for scene_data in gltf_data['scenes']:
                scene = self._parse_scene(scene_data)
                model['scenes'].append(scene)
        
        return model
    
    def _parse_material(self, material_data):
        """Parse material data from glTF"""
        material = {
            'pbr': material_data.get('pbrMetallicRoughness', {}),
            'normal_texture': material_data.get('normalTexture'),
            'occlusion_texture': material_data.get('occlusionTexture'),
            'emissive_texture': material_data.get('emissiveTexture'),
            'alpha_mode': material_data.get('alphaMode', 'OPAQUE'),
            'alpha_cutoff': material_data.get('alphaCutoff', 0.5),
            'double_sided': material_data.get('doubleSided', False),
            'emissive_factor': material_data.get('emissiveFactor', [0.0, 0.0, 0.0])
        }
        return material
    
    def _parse_mesh(self, mesh_data, gltf_data, binary_data):
        """Parse mesh data from glTF"""
        mesh = {
            'primitives': [],
            'name': mesh_data.get('name', 'unnamed_mesh')
        }
        
        for primitive_data in mesh_data['primitives']:
            primitive = self._parse_primitive(primitive_data, gltf_data, binary_data)
            mesh['primitives'].append(primitive)
        
        return mesh
    
    def _parse_primitive(self, primitive_data, gltf_data, binary_data):
        """Parse primitive data from glTF"""
        primitive = {
            'attributes': {},
            'indices': None,
            'material': primitive_data.get('material'),
            'mode': primitive_data.get('mode', PrimitiveMode.TRIANGLES)
        }
        
        # Parse attributes
        for attr_name, accessor_idx in primitive_data['attributes'].items():
            accessor = gltf_data['accessors'][accessor_idx]
            buffer_view = gltf_data['bufferViews'][accessor['bufferView']]
            
            # Get data from binary buffer
            start = buffer_view['byteOffset'] + accessor.get('byteOffset', 0)
            count = accessor['count']
            component_type = ComponentType(accessor['componentType'])
            type_size = self._get_component_type_size(component_type)
            
            # Calculate stride
            stride = buffer_view.get('byteStride', 0)
            if stride == 0:
                accessor_type = AccessorType(accessor['type'])
                type_count = self._get_accessor_type_count(accessor_type)
                stride = type_count * type_size
            
            # Extract data
            data = []
            for i in range(count):
                offset = start + i * stride
                if accessor['type'] == 'VEC3':
                    x = self._read_component(binary_data, offset, component_type)
                    y = self._read_component(binary_data, offset + type_size, component_type)
                    z = self._read_component(binary_data, offset + 2 * type_size, component_type)
                    data.append([x, y, z])
                elif accessor['type'] == 'VEC2':
                    x = self._read_component(binary_data, offset, component_type)
                    y = self._read_component(binary_data, offset + type_size, component_type)
                    data.append([x, y])
                elif accessor['type'] == 'SCALAR':
                    val = self._read_component(binary_data, offset, component_type)
                    data.append(val)
            
            primitive['attributes'][attr_name] = np.array(data, dtype=np.float32)
        
        # Parse indices if present
        if 'indices' in primitive_data:
            accessor = gltf_data['accessors'][primitive_data['indices']]
            buffer_view = gltf_data['bufferViews'][accessor['bufferView']]
            
            start = buffer_view['byteOffset'] + accessor.get('byteOffset', 0)
            count = accessor['count']
            component_type = ComponentType(accessor['componentType'])
            type_size = self._get_component_type_size(component_type)
            
            indices = []
            for i in range(count):
                offset = start + i * type_size
                val = self._read_component(binary_data, offset, component_type)
                indices.append(val)
            
            primitive['indices'] = np.array(indices, dtype=np.uint32)
        
        return primitive
    
    def _parse_node(self, node_data):
        """Parse node data from glTF"""
        node = {
            'mesh': node_data.get('mesh'),
            'translation': node_data.get('translation', [0, 0, 0]),
            'rotation': node_data.get('rotation', [0, 0, 0, 1]),  # [x, y, z, w]
            'scale': node_data.get('scale', [1, 1, 1]),
            'matrix': node_data.get('matrix'),
            'children': node_data.get('children', [])
        }
        return node
    
    def _parse_scene(self, scene_data):
        """Parse scene data from glTF"""
        scene = {
            'name': scene_data.get('name', 'unnamed_scene'),
            'nodes': scene_data.get('nodes', [])
        }
        return scene
    
    def _get_component_type_size(self, component_type):
        """Get size in bytes for a component type"""
        sizes = {
            ComponentType.BYTE: 1,
            ComponentType.UNSIGNED_BYTE: 1,
            ComponentType.SHORT: 2,
            ComponentType.UNSIGNED_SHORT: 2,
            ComponentType.UNSIGNED_INT: 4,
            ComponentType.FLOAT: 4
        }
        return sizes[component_type]
    
    def _get_accessor_type_count(self, accessor_type):
        """Get number of components for an accessor type"""
        counts = {
            AccessorType.SCALAR: 1,
            AccessorType.VEC2: 2,
            AccessorType.VEC3: 3,
            AccessorType.VEC4: 4,
            AccessorType.MAT2: 4,
            AccessorType.MAT3: 9,
            AccessorType.MAT4: 16
        }
        return counts[accessor_type]
    
    def _read_component(self, binary_data, offset, component_type):
        """Read a component from binary data"""
        if component_type == ComponentType.FLOAT:
            return struct.unpack_from('<f', binary_data, offset)[0]
        elif component_type == ComponentType.UNSIGNED_INT:
            return struct.unpack_from('<I', binary_data, offset)[0]
        elif component_type == ComponentType.UNSIGNED_SHORT:
            return struct.unpack_from('<H', binary_data, offset)[0]
        elif component_type == ComponentType.UNSIGNED_BYTE:
            return struct.unpack_from('<B', binary_data, offset)[0]
        elif component_type == ComponentType.SHORT:
            return struct.unpack_from('<h', binary_data, offset)[0]
        elif component_type == ComponentType.BYTE:
            return struct.unpack_from('<b', binary_data, offset)[0]
        else:
            raise ValueError(f"Unsupported component type: {component_type}")
    
    def render_model(self, model_id, model_matrix=None):
        """Render a loaded model"""
        if model_id not in self.models:
            print(f"Model {model_id} not found")
            return
        
        model = self.models[model_id]
        
        if model_matrix is not None:
            glPushMatrix()
            glMultMatrixf(model_matrix)
        
        # Render all meshes in the model
        for mesh in model['meshes']:
            for primitive in mesh['primitives']:
                self._render_primitive(primitive, model)
        
        if model_matrix is not None:
            glPopMatrix()
    
    def _render_primitive(self, primitive, model):
        """Render a primitive"""
        # Set up vertex attributes
        vertices = primitive['attributes'].get('POSITION', np.array([]))
        normals = primitive['attributes'].get('NORMAL', np.array([]))
        texcoords = primitive['attributes'].get('TEXCOORD_0', np.array([]))
        
        if len(vertices) == 0:
            return
        
        # Enable client states
        glEnableClientState(GL_VERTEX_ARRAY)
        glVertexPointer(3, GL_FLOAT, 0, vertices)
        
        if len(normals) > 0:
            glEnableClientState(GL_NORMAL_ARRAY)
            glNormalPointer(GL_FLOAT, 0, normals)
        
        if len(texcoords) > 0:
            glEnableClientState(GL_TEXTURE_COORD_ARRAY)
            glTexCoordPointer(2, GL_FLOAT, 0, texcoords)
        
        # Draw elements
        if primitive['indices'] is not None:
            glDrawElements(primitive['mode'], len(primitive['indices']), GL_UNSIGNED_INT, primitive['indices'])
        else:
            glDrawArrays(primitive['mode'], 0, len(vertices))
        
        # Disable client states
        glDisableClientState(GL_VERTEX_ARRAY)
        if len(normals) > 0:
            glDisableClientState(GL_NORMAL_ARRAY)
        if len(texcoords) > 0:
            glDisableClientState(GL_TEXTURE_COORD_ARRAY)

    def load_obj(self, filepath):
        """Load an OBJ model from file"""
        vertices = []
        texcoords = []
        normals = []
        faces = []
        
        with open(filepath, 'r') as f:
            for line in f:
                line = line.strip()
                if line.startswith('v '):
                    parts = line.split()[1:4]
                    vertices.append([float(x) for x in parts])
                elif line.startswith('vt '):
                    parts = line.split()[1:3]
                    texcoords.append([float(x) for x in parts])
                elif line.startswith('vn '):
                    parts = line.split()[1:4]
                    normals.append([float(x) for x in parts])
                elif line.startswith('f '):
                    face = []
                    parts = line.split()[1:]
                    for part in parts:
                        indices = part.split('/')
                        vertex_idx = int(indices[0]) - 1
                        texcoord_idx = int(indices[1]) - 1 if len(indices) > 1 and indices[1] else -1
                        normal_idx = int(indices[2]) - 1 if len(indices) > 2 and indices[2] else -1
                        face.append((vertex_idx, texcoord_idx, normal_idx))
                    faces.append(face)
        
        # Convert to indexed format for OpenGL
        indexed_vertices = []
        indexed_texcoords = []
        indexed_normals = []
        vertex_indices = []
        
        vertex_dict = {}
        index_counter = 0
        
        for face in faces:
            face_indices = []
            for vertex_data in face:
                vertex_idx, texcoord_idx, normal_idx = vertex_data
                
                # Create a unique key for this combination
                key = (vertex_idx, texcoord_idx, normal_idx)
                
                if key in vertex_dict:
                    # Use existing index
                    idx = vertex_dict[key]
                else:
                    # Create new vertex
                    vertex = vertices[vertex_idx]
                    indexed_vertices.append(vertex)
                    
                    if texcoord_idx >= 0:
                        texcoord = texcoords[texcoord_idx]
                        indexed_texcoords.append(texcoord)
                    
                    if normal_idx >= 0:
                        normal = normals[normal_idx]
                        indexed_normals.append(normal)
                    
                    idx = index_counter
                    vertex_dict[key] = idx
                    index_counter += 1
                
                face_indices.append(idx)
            
            # Convert to triangles if it's a quad
            if len(face_indices) == 4:
                # Triangulate quad: 0,1,2 and 0,2,3
                vertex_indices.extend([face_indices[0], face_indices[1], face_indices[2]])
                vertex_indices.extend([face_indices[0], face_indices[2], face_indices[3]])
            elif len(face_indices) == 3:
                vertex_indices.extend(face_indices)
        
        # Create the model structure
        model_id = os.path.basename(filepath).replace('.obj', '')
        primitive = {
            'attributes': {
                'POSITION': np.array(indexed_vertices, dtype=np.float32)
            },
            'indices': np.array(vertex_indices, dtype=np.uint32),
            'material': None,
            'mode': PrimitiveMode.TRIANGLES
        }
        
        if indexed_normals:
            primitive['attributes']['NORMAL'] = np.array(indexed_normals, dtype=np.float32)
        if indexed_texcoords:
            primitive['attributes']['TEXCOORD_0'] = np.array(indexed_texcoords, dtype=np.float32)
        
        mesh = {
            'primitives': [primitive],
            'name': model_id
        }
        
        model = {
            'meshes': [mesh],
            'nodes': [],
            'scenes': [],
            'materials': [],
            'textures': [],
            'accessors': [],
            'buffer_views': [],
            'buffers': [],
            'binary_data': None
        }
        
        self.models[model_id] = model
        return model_id


class G3DRenderer:
    def __init__(self, width=800, height=600):
        self.width = width
        self.height = height
        self.model_loader = G3DModelLoader()
        self.rotation_x = 0
        self.rotation_y = 0
        self.zoom = -5.0
        self.mouse_down = False
        self.last_mouse_pos = (0, 0)
        self.selected_model = None
        
        # Initialize pygame
        pygame.init()
        self.screen = pygame.display.set_mode((width, height), pygame.OPENGL | pygame.DOUBLEBUF)
        pygame.display.set_caption("G3D Model Viewer")
        
        # Initialize OpenGL
        self._init_opengl()
        
    def _init_opengl(self):
        """Initialize OpenGL settings"""
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_LIGHTING)
        glEnable(GL_LIGHT0)
        glEnable(GL_COLOR_MATERIAL)
        glColorMaterial(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE)
        
        # Set up lighting
        glLightfv(GL_LIGHT0, GL_POSITION, [5, 5, 5, 1])
        glLightfv(GL_LIGHT0, GL_AMBIENT, [0.2, 0.2, 0.2, 1])
        glLightfv(GL_LIGHT0, GL_DIFFUSE, [0.8, 0.8, 0.8, 1])
        glLightfv(GL_LIGHT0, GL_SPECULAR, [1, 1, 1, 1])
        
        # Set up material properties
        glMaterialfv(GL_FRONT, GL_AMBIENT, [0.2, 0.2, 0.2, 1])
        glMaterialfv(GL_FRONT, GL_DIFFUSE, [0.8, 0.8, 0.8, 1])
        glMaterialfv(GL_FRONT, GL_SPECULAR, [1, 1, 1, 1])
        glMaterialf(GL_FRONT, GL_SHININESS, 50)
        
        # Set up projection
        glMatrixMode(GL_PROJECTION)
        gluPerspective(45, self.width / self.height, 0.1, 100.0)
        glMatrixMode(GL_MODELVIEW)
    
    def load_model(self, filepath):
        """Load a model from file (supports both glTF and OBJ)"""
        if filepath.lower().endswith('.gltf'):
            model_id = self.model_loader.load_gltf(filepath)
        elif filepath.lower().endswith('.obj'):
            model_id = self.model_loader.load_obj(filepath)
        else:
            raise ValueError(f"Unsupported file format: {filepath}")
        
        self.selected_model = model_id
        return model_id
    
    def handle_events(self):
        """Handle pygame events"""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:  # Left mouse button
                    self.mouse_down = True
                    self.last_mouse_pos = event.pos
                elif event.button == 4:  # Mouse wheel up
                    self.zoom += 0.5
                elif event.button == 5:  # Mouse wheel down
                    self.zoom -= 0.5
            elif event.type == pygame.MOUSEBUTTONUP:
                if event.button == 1:  # Left mouse button
                    self.mouse_down = False
            elif event.type == pygame.MOUSEMOTION:
                if self.mouse_down:
                    dx = event.pos[0] - self.last_mouse_pos[0]
                    dy = event.pos[1] - self.last_mouse_pos[1]
                    self.rotation_y += dx * 0.5
                    self.rotation_x += dy * 0.5
                    self.last_mouse_pos = event.pos
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return False
                elif event.key == pygame.K_l:  # Load model
                    self.show_file_dialog()
                elif event.key == pygame.K_r:  # Reset view
                    self.rotation_x = 0
                    self.rotation_y = 0
                    self.zoom = -5.0
        return True
    
    def show_file_dialog(self):
        """Show a simple file dialog for loading models"""
        import tkinter as tk
        from tkinter import filedialog
        tk.Tk().withdraw()  # Hide the root window
        file_path = filedialog.askopenfilename(
            title="Select a 3D model file",
            filetypes=[
                ("glTF files", "*.gltf"),
                ("OBJ files", "*.obj"),
                ("All supported", "*.gltf *.obj"),
                ("All files", "*.*")
            ]
        )
        if file_path:
            try:
                self.load_model(file_path)
                print(f"Loaded model: {file_path}")
            except Exception as e:
                print(f"Error loading model: {e}")
    
    def render(self):
        """Render the scene"""
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        
        glLoadIdentity()
        glTranslatef(0, 0, self.zoom)
        glRotatef(self.rotation_x, 1, 0, 0)
        glRotatef(self.rotation_y, 0, 1, 0)
        
        # Render the selected model
        if self.selected_model:
            self.model_loader.render_model(self.selected_model)
        
        pygame.display.flip()
    
    def run(self):
        """Main render loop"""
        clock = pygame.time.Clock()
        running = True
        
        while running:
            running = self.handle_events()
            self.render()
            clock.tick(60)
        
        pygame.quit()


class ShapeGenerator:
    """Utility class to generate basic 3D shapes"""
    
    @staticmethod
    def create_cube(size=1.0):
        """Create a simple cube"""
        # Define vertices for a cube
        vertices = [
            # Front face
            [-size, -size,  size],  # 0
            [ size, -size,  size],  # 1
            [ size,  size,  size],  # 2
            [-size,  size,  size],  # 3
            # Back face
            [-size, -size, -size],  # 4
            [ size, -size, -size],  # 5
            [ size,  size, -size],  # 6
            [-size,  size, -size],  # 7
        ]
        
        # Define faces (triangles) for the cube
        faces = [
            # Front face
            [0, 1, 2],
            [0, 2, 3],
            # Right face
            [1, 5, 6],
            [1, 6, 2],
            # Back face
            [5, 4, 7],
            [5, 7, 6],
            # Left face
            [4, 0, 3],
            [4, 3, 7],
            # Top face
            [3, 2, 6],
            [3, 6, 7],
            # Bottom face
            [4, 5, 1],
            [4, 1, 0],
        ]
        
        # Create normals (for each face)
        normals = []
        for face in faces:
            # Calculate face normal using first 3 vertices
            v0 = vertices[face[0]]
            v1 = vertices[face[1]]
            v2 = vertices[face[2]]
            
            # Calculate normal vector
            u = [v1[0] - v0[0], v1[1] - v0[1], v1[2] - v0[2]]
            v = [v2[0] - v0[0], v2[1] - v0[1], v2[2] - v0[2]]
            
            normal = [
                u[1]*v[2] - u[2]*v[1],
                u[2]*v[0] - u[0]*v[2],
                u[0]*v[1] - u[1]*v[0]
            ]
            
            # Normalize
            length = (normal[0]**2 + normal[1]**2 + normal[2]**2)**0.5
            if length > 0:
                normal = [n/length for n in normal]
            
            normals.extend([normal, normal, normal])  # One normal per vertex in the face
        
        # Flatten vertices and normals for indexed rendering
        indexed_vertices = []
        indexed_normals = []
        vertex_indices = []
        
        for i, face in enumerate(faces):
            for vertex_idx in face:
                indexed_vertices.append(vertices[vertex_idx])
                indexed_normals.append(normals[i*3 + face.index(vertex_idx)])
                vertex_indices.append(len(indexed_vertices) - 1)
        
        # Create the model structure
        model_id = "cube"
        primitive = {
            'attributes': {
                'POSITION': np.array(indexed_vertices, dtype=np.float32),
                'NORMAL': np.array(indexed_normals, dtype=np.float32),
            },
            'indices': np.array(vertex_indices, dtype=np.uint32),
            'material': None,
            'mode': PrimitiveMode.TRIANGLES
        }
        
        mesh = {
            'primitives': [primitive],
            'name': model_id
        }
        
        model = {
            'meshes': [mesh],
            'nodes': [],
            'scenes': [],
            'materials': [],
            'textures': [],
            'accessors': [],
            'buffer_views': [],
            'buffers': [],
            'binary_data': None
        }
        
        return model_id, model


def main():
    # Example usage
    renderer = G3DRenderer(1024, 768)
    
    # Add a default cube if no model is loaded
    cube_id, cube_model = ShapeGenerator.create_cube()
    renderer.model_loader.models[cube_id] = cube_model
    renderer.selected_model = cube_id
    
    print("G3D Model Viewer")
    print("Controls:")
    print("- Mouse drag: Rotate model")
    print("- Mouse wheel: Zoom in/out")
    print("- L key: Load model from file")
    print("- R key: Reset view")
    print("- ESC: Quit")
    print()
    print("Default cube loaded. Press 'L' to load a 3D model file (glTF or OBJ format)")
    print("\n\nNow working only glTF format")

    renderer.run()


if __name__ == "__main__":
    main()