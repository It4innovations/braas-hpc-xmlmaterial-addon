# BRaaS-HPC-XMLMaterial Blender Addon

A Blender add-on that exports Cycles shader node trees to the Cycles XML shader format, for HPC rendering workflows and standalone Cycles renderers.

## Overview

**BRaaS-HPC-XMLMaterial** converts the shader of a Blender material, world or light to XML. The XML is read by [CyclesPhi](https://github.com/It4innovations/cyclesphi), a standalone Cycles renderer, so a scene can be rendered outside of Blender, for example on an HPC cluster.

The conversion follows the way Blender passes shaders to Cycles. CyclesPhi therefore builds the same shader graph as Cycles inside Blender.

The add-on adds an **XML** panel to the sidebar of the Shader Editor. The exported XML is written to the text data-block "XML_EXPORT", which you can view in the Text Editor and save to a file.

## Features

- **Export Shader**: Exports the whole shader graph of a material, world or light, including all nodes, values and links.
  - Node groups are inlined, reroutes and muted nodes are resolved, and only the active Cycles output node is used.
  - The material settings (e.g. pass index, displacement method, volume sampling) are exported too.
  - A material, world or light without a node tree is exported with the default graph that Cycles uses.
- **Export Node**: Exports the active node with its settings and input values, without links.
- **Auto-Export Timer**: Re-exports the shader periodically while you edit it.
- **Wide node support**: Almost all Cycles shader nodes, see [Supported Node Types](#supported-node-types).
- **Value conversion like Cycles**: Colors, vectors, enums, color ramps, curves, image settings and texture mappings are converted the same way as Blender does for Cycles.

## Requirements

- **Blender**: 5.2 or newer
- **Operating System**: Windows, macOS, or Linux (any platform that supports Blender 5.2+)
- **Reader**: [CyclesPhi](https://github.com/It4innovations/cyclesphi) (`src/app/cycles_xml_bin.cpp`). Its shader nodes must match the socket table of the add-on, see [Socket Table Generator](#socket-table-generator).

## Installation

### Step 1: Download the Addon

1. Download `braas-hpc-xmlmaterial-v5.2.0.zip` from https://github.com/It4innovations/braas-hpc-xmlmaterial-addon/releases

### Step 2: Install in Blender

1. Open Blender
2. Go to `Edit` → `Preferences` → `Add-ons`
3. Open the drop-down menu in the top right corner and choose `Install from Disk...`
4. Navigate to the downloaded ZIP file and select it
5. Enable the add-on by checking the checkbox next to "BRaaS-HPC-XMLMaterial"

The add-on has no settings in the preferences.

## Usage

### Accessing the Addon

Once installed, the add-on adds a new panel to Blender's **Shader Editor**:

1. Switch to the **Shading** workspace or open the **Shader Editor**
2. Look for the **XML** tab in the right sidebar (press `N` if the sidebar is hidden)
3. The panel contains the **Export Shader** and **Export Node** buttons and the **Auto-Export Timer** box

The buttons are disabled when the editor shows no shader.

### Exporting a Complete Shader

1. Show the shader in the **Shader Editor**: select an object with a material or a light (shader type **Object**), or switch the shader type to **World**
2. In the **XML** panel, click **Export Shader**
3. Open a **Text Editor** and select the text "XML_EXPORT"
4. To save it, choose `Text` → `Save As...` in the Text Editor

The whole shader is exported, even when the editor shows the inside of a node group.

Each export replaces the content of "XML_EXPORT". Rename the text if you want to keep a previous export.

### Exporting a Single Node

1. In the **Shader Editor**, click the node you want to export to make it active
2. In the **XML** panel, click **Export Node**
3. View the result in the text "XML_EXPORT" in the **Text Editor**

The node is exported with its settings and input values, but without links. Output, group, group input/output and reroute nodes are resolved only when you export the whole shader; for them, the export contains no node.

### Auto-Export Timer

The **Auto-Export Timer** box of the **XML** panel re-exports the shader shown in the first open
**Shader Editor** periodically into "XML_EXPORT":

1. Check **Enable Timer**
2. Set **FPS** to the number of exports per second (1-60)
3. Uncheck **Enable Timer** to stop it

The setting is saved in the .blend file: when you open a file that was saved with **Enable Timer** checked, the timer starts again automatically.

### Image and IES Files on the Cluster

CyclesPhi runs on Linux, where the image and IES paths of the workstation do not exist. Set
**Remote Texture Directory** in the add-on preferences (**Edit** → **Preferences** → **Add-ons** →
**BRaaS-HPC-XMLMaterial**) to an absolute directory on the cluster and copy the files there:
the XML then refers to `<directory>/<file name>`. When it is empty, the absolute paths of the
exporting machine are written, and **Export Shader** / **Export Node** warn about Windows paths.

### Warnings

Nodes, links and values that cannot be exported are skipped. The add-on prints a message for each of them to the system console, starting with `BRaaS-HPC-XMLMaterial:`. On Windows, open it with `Window` → `Toggle System Console`.

### Understanding the Output

The conversion follows Blender's Cycles synchronization (`intern/cycles/blender/shader.cpp`), so
CyclesPhi builds the same shader graph as Cycles inside Blender. The exported XML includes:

- **Shader root element**: The shader name (`default_background` for a World, which CyclesPhi
  assigns to the scene background) and the material settings as `<socket>` children
- **Node elements**: The Cycles node type (e.g. `principled_bsdf`) and a unique node name
- **Socket elements**: Node parameters and input values, written with both the Cycles socket
  `name` and `ui_name`, which the reader requires to match
- **Connect elements**: Links between Cycles sockets; `output` is the shader graph output

Node groups are inlined, reroutes and muted nodes are resolved, and only the active Cycles
material output is used, all connected through proxy nodes (`convert_<type>_to_<type>`) like in
Blender.

Example XML structure:
```xml
<?xml version="1.0" ?>
<shader name="Material">
  <socket name="volume_step_rate" ui_name="Volume Step Rate" value="1.0" />
  <principled_bsdf name="Principled BSDF">
    <socket name="base_color" ui_name="Base Color" value="0.8 0.8 0.8 0.0" />
    <socket name="roughness" ui_name="Roughness" value="0.5" />
  </principled_bsdf>
  <connect from_node="Principled BSDF" from_socket="BSDF" from_socket_ui="BSDF"
           to_node="output" to_socket="surface" to_socket_ui="Surface" />
</shader>
```

Array values (color ramps, curves) are written inline, as read by
`xml_read_shader_graph_from_string()`. When the shader is part of a scene file loaded with its
`.xml.bin` companion, pass a `bytearray` as `binary` to `export_shader()`; the arrays are then
appended to it and the sockets hold byte offsets into it.

### Limitations

- Not exported: Script (OSL) nodes, sampled attribute outputs of the Raycast node, and Boolean
  Math, Integer Math and Get Vector Component nodes (not available in CyclesPhi).
- Inputs that the Cycles nodes of CyclesPhi do not have yet (e.g. Glass BSDF anisotropy and
  Principled BSDF transmission dispersion added in Blender 5.3) are skipped.
- Packed, generated, movie and modified (unsaved) images are exported by their file path, which
  may not contain the current pixels. Save or unpack the images before exporting.
- Without **Remote Texture Directory**, image and IES file paths are written as absolute paths
  of the exporting machine. Review them before you use the XML on another machine or share it.
  With it, files with the same name in different local directories get the same remote path.
- The Texture Coordinate node stores the current transform of its object.

## Technical Details

### Supported Node Types

The add-on maps Blender's Cycles shader nodes to Cycles nodes (`braas_hpc_xmlmaterial_map.py`):

- **Shaders**: Add Shader, Mix Shader, Principled BSDF, Diffuse BSDF, Glossy BSDF, Metallic BSDF, Glass BSDF, Refraction BSDF, Emission, Background, Holdout, Transparent BSDF, Translucent BSDF, Ray Portal BSDF, Sheen BSDF, Subsurface Scattering, Toon BSDF, Hair BSDF, Principled Hair BSDF
- **Volume**: Volume Scatter, Volume Absorption, Volume Coefficients, Principled Volume
- **Textures**: Image Texture, Environment Texture, Noise Texture, Gabor Texture, Wave Texture, Voronoi Texture, Magic Texture, Gradient Texture, Brick Texture, Checker Texture, IES Texture, Sky Texture, White Noise Texture
- **Color**: RGB Curves, Color Ramp, Mix (Float, Color and Vector), Mix Color (legacy), Brightness/Contrast, Gamma, Hue/Saturation/Value, Invert Color, RGB to BW, Separate/Combine Color, Blackbody, Wavelength
- **Vector**: Mapping, Normal, Normal Map, Bump, Displacement, Vector Displacement, Vector Transform, Vector Rotate, Vector Curves, Radial Tiling, Separate/Combine XYZ
- **Input**: Texture Coordinate, Geometry, Camera Data, Layer Weight, Fresnel, Light Path, Light Falloff, Object Info, Particle Info, Curves Info, Point Info, Volume Info, Attribute, Color Attribute, UV Map, Tangent, Wireframe, Ambient Occlusion, Bevel, Raycast, Scene Time
- **Converter**: Math, Vector Math, Map Range (Float and Vector), Clamp, Float Curve
- **Constants**: Value, RGB, Vector, Boolean and Integer input nodes
- **Output**: Material, World and Light Output (mapped to the graph output), AOV Output

Frames are ignored.

### File Structure

- `__init__.py`: Add-on registration and metadata
- `braas_hpc_xmlmaterial_panel.py`: Shader Editor panel, export operators and auto-export timer
- `braas_hpc_xmlmaterial_convert.py`: Conversion of Blender shader nodes to XML
- `braas_hpc_xmlmaterial_map.py`: Blender node to Cycles node class mapping
- `braas_hpc_xmlmaterial_sockets.py`: Cycles node sockets, generated by `tools/generate_cycles_sockets.py`
- `braas_hpc_xmlmaterial_pref.py`: Add-on preferences (no settings yet)

### Socket Table Generator

The CyclesPhi XML reader looks up every `<socket>` and `<connect>` by its Cycles socket name. The
add-on takes these names from `braas_hpc_xmlmaterial_sockets.py`, which is generated from the
CyclesPhi sources (`src/scene/shader_nodes.cpp` and `src/scene/shader.cpp`). Do not edit it by hand.

Re-run the generator when the Cycles shader nodes of CyclesPhi change:

```
python tools/generate_cycles_sockets.py <cyclesphi_root> [output.py]
```

Without `output.py`, it overwrites `addons/braas_hpc_xmlmaterial/braas_hpc_xmlmaterial_sockets.py`.
The tool needs Python 3 only, not Blender.

# License
This software is licensed under the terms of the [GNU General Public License](https://github.com/It4innovations/braas-hpc-xmlmaterial-addon/blob/main/LICENSE), version 3 or (at your option) any later version (GPL-3.0-or-later).


# Acknowledgement
This work was supported by the Ministry of Education, Youth and Sports of the Czech Republic through the e-INFRA CZ (ID:90254).

This work was supported by the SPACE project. This project has received funding from the European High- Performance Computing Joint Undertaking (JU) under grant agreement No 101093441. This project has received funding from the Ministry of Education, Youth and Sports of the Czech Republic (ID: MC2304).

# Development
AI agent harnesses were used for selected development, testing, and optimization tasks.
