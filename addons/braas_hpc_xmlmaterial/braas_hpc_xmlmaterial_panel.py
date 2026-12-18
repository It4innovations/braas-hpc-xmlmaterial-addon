#####################################################################################################################
# Copyright(C) 2011-2025 IT4Innovations National Supercomputing Center, VSB - Technical University of Ostrava
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.
#
#####################################################################################################################
"""Shader Editor panel, export operators and the auto-export timer of BRaaS-HPC-XMLMaterial.

The exported XML is written into the text data-block XML_EXPORT (Text Editor).
"""
import bpy
from bpy.app.handlers import persistent
from bpy.props import BoolProperty, IntProperty

from . import braas_hpc_xmlmaterial_convert

# Name of the text data-block that receives the exported XML.
TEXT_NAME = "XML_EXPORT"

# Global variable to track timer
_timer_running = False


def write_text_block(text_name, content):
    """Replace the content of a text data-block, creating it when it does not exist."""
    if text_name in bpy.data.texts:
        text_data = bpy.data.texts[text_name]
    else:
        text_data = bpy.data.texts.new(name=text_name)
    text_data.clear()
    text_data.write(content)
    return text_data


def report_path_warnings(operator):
    """Show the warnings about local file paths of the last export (image / IES files)."""
    warnings = braas_hpc_xmlmaterial_convert.path_warnings
    for message in warnings[:3]:
        operator.report({'WARNING'}, message)
    if len(warnings) > 3:
        operator.report({'WARNING'}, f"{len(warnings) - 3} more local paths, see the console.")


def is_shader_editor(context):
    """True when the context is a Node Editor in shader mode."""
    space = getattr(context, "space_data", None)
    return space is not None and space.type == 'NODE_EDITOR' and space.tree_type == 'ShaderNodeTree'


# Timer function
def auto_export_timer():
    """Timer function that exports shader periodically"""
    global _timer_running
    
    # Get the scene properties
    scene = bpy.context.scene
    if not scene.xmlmaterial_timer_enabled:
        _timer_running = False
        return None  # Stop the timer
    
    # Export shader
    try:
        node_tree = None
        shader = None
        
        # Find NODE_EDITOR area since context.space_data is None in timer.
        # Without a window (background mode, during file loading) there is nothing to export.
        screen = bpy.context.screen
        for area in (screen.areas if screen is not None else ()):
            if area.type == 'NODE_EDITOR':
                for space in area.spaces:
                    if space.type == 'NODE_EDITOR' and space.tree_type == 'ShaderNodeTree':
                        node_tree = space.edit_tree
                        shader = space.id
                        break
                if node_tree:
                    break
        
        if node_tree and shader:
            pretty_xml = braas_hpc_xmlmaterial_convert.export_shader(shader, node_tree)
            write_text_block(TEXT_NAME, pretty_xml)
    except Exception as e:
        print(f"BRaaS-HPC-XMLMaterial: auto-export error: {e}")
    
    # Return the interval for next timer call (in seconds)
    return 1.0 / scene.xmlmaterial_timer_fps if scene.xmlmaterial_timer_fps > 0 else 1.0

def start_auto_export_timer():
    """Start the auto-export timer"""
    global _timer_running
    # Check the registration, not only the flag: loading a .blend file removes non-persistent
    # timers, which would leave _timer_running set and the timer could never be started again.
    if not bpy.app.timers.is_registered(auto_export_timer):
        _timer_running = True
        bpy.app.timers.register(auto_export_timer, first_interval=0.1)

def stop_auto_export_timer():
    """Stop the auto-export timer"""
    global _timer_running
    if _timer_running:
        _timer_running = False
        if bpy.app.timers.is_registered(auto_export_timer):
            bpy.app.timers.unregister(auto_export_timer)

@persistent
def restore_timer_after_load(*_args):
    """load_post handler: loading a .blend file removes the timer and does not call the
    update callback of Enable Timer, so start the timer again when the loaded scene has it
    enabled (e.g. a file saved with Enable Timer checked)."""
    scene = bpy.context.scene
    if scene is not None and getattr(scene, "xmlmaterial_timer_enabled", False):
        start_auto_export_timer()
    else:
        stop_auto_export_timer()

def update_timer_enabled(self, context):
    """Callback when timer checkbox is toggled"""
    if context.scene.xmlmaterial_timer_enabled:
        start_auto_export_timer()
    else:
        stop_auto_export_timer()

class XMLMATERIAL_PT_MaterialPanel(bpy.types.Panel):
    bl_label = "XML"
    bl_idname = "XMLMATERIAL_PT_material_panel"
    bl_space_type = 'NODE_EDITOR'  # Ensures the panel appears in the Shader Editor
    bl_region_type = 'UI'  # Adds the panel to the right sidebar
    bl_category = 'XML'  # Tab name in the Shader Editor
    bl_context = 'shader'  # Restricts the panel to the Shader Editor context

    def draw(self, context):
        layout = self.layout
        col = layout.column()
        col.operator("braas_hpc_xmlmaterial.export_shader", text="Export Shader")
        col.operator("braas_hpc_xmlmaterial.export_node", text="Export Node")
        #col.operator("braas_hpc_xmlmaterial.import", text="Import")
        
        # Add separator
        col.separator()
        
        # Auto-export timer settings
        box = col.box()
        box.label(text="Auto-Export Timer:")
        box.prop(context.scene, "xmlmaterial_timer_enabled", text="Enable Timer")
        box.prop(context.scene, "xmlmaterial_timer_fps", text="FPS")

class XMLMATERIAL_OT_ExportShader(bpy.types.Operator):
    """Export the shader node tree shown in the Shader Editor to the XML_EXPORT text"""
    bl_idname = "braas_hpc_xmlmaterial.export_shader"
    bl_label = "Export Shader"

    @classmethod
    def poll(cls, context):
        # A data-block without a node tree is exported with the default Cycles graph.
        return is_shader_editor(context) and (context.space_data.edit_tree is not None or
                                              context.space_data.id is not None)

    def execute(self, context):
        node_tree = context.space_data.edit_tree
        shader = context.space_data.id

        pretty_xml = braas_hpc_xmlmaterial_convert.export_shader(shader, node_tree)
        write_text_block(TEXT_NAME, pretty_xml)
        report_path_warnings(self)

        # Print confirmation
        print(f"Text '{TEXT_NAME}' is ready in the Text Editor.")

        return {'FINISHED'}
    
class XMLMATERIAL_OT_ExportNode(bpy.types.Operator):
    """Export the active node of the Shader Editor to the XML_EXPORT text"""
    bl_idname = "braas_hpc_xmlmaterial.export_node"
    bl_label = "Export Node"

    @classmethod
    def poll(cls, context):
        return is_shader_editor(context) and context.space_data.edit_tree is not None

    def execute(self, context):
        node_tree = context.space_data.edit_tree
        shader = context.space_data.id
        active_node = node_tree.nodes.active
        if active_node:
            pretty_xml = braas_hpc_xmlmaterial_convert.export_node(shader, active_node)
            write_text_block(TEXT_NAME, pretty_xml)
            report_path_warnings(self)

            # Print confirmation
            print(f"Text '{TEXT_NAME}' is ready in the Text Editor.")
        else:
            print(f"No Active Node")

        return {'FINISHED'}

class XMLMATERIAL_OT_Import(bpy.types.Operator):
    """Placeholder for a future XML import, does nothing (its button is hidden)"""
    bl_idname = "braas_hpc_xmlmaterial.import"
    bl_label = "Import"

    def execute(self, context):
        return {'FINISHED'}
    
def register():
    bpy.utils.register_class(XMLMATERIAL_PT_MaterialPanel)
    bpy.utils.register_class(XMLMATERIAL_OT_ExportShader)
    bpy.utils.register_class(XMLMATERIAL_OT_ExportNode)
    bpy.utils.register_class(XMLMATERIAL_OT_Import)
    
    # Register properties
    bpy.types.Scene.xmlmaterial_timer_enabled = BoolProperty(
        name="Enable Timer",
        description="Enable automatic shader export timer",
        default=False,
        update=update_timer_enabled
    )
    
    bpy.types.Scene.xmlmaterial_timer_fps = IntProperty(
        name="Timer FPS",
        description="Frames per second for auto-export timer",
        default=1,
        min=1,
        max=60,
        soft_min=1,
        soft_max=10
    )

    if restore_timer_after_load not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(restore_timer_after_load)

def unregister():
    # Stop timer before unregistering
    if restore_timer_after_load in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(restore_timer_after_load)
    stop_auto_export_timer()
    
    bpy.utils.unregister_class(XMLMATERIAL_PT_MaterialPanel)
    bpy.utils.unregister_class(XMLMATERIAL_OT_ExportShader)
    bpy.utils.unregister_class(XMLMATERIAL_OT_ExportNode)
    bpy.utils.unregister_class(XMLMATERIAL_OT_Import)
    
    # Unregister properties
    del bpy.types.Scene.xmlmaterial_timer_enabled
    del bpy.types.Scene.xmlmaterial_timer_fps

if __name__ == "__main__":
    register()

