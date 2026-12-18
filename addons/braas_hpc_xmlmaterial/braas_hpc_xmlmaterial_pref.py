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
"""Add-on preferences of BRaaS-HPC-XMLMaterial."""

import bpy

ADDON_NAME = 'braas_hpc_xmlmaterial'

#######################XmlmaterialPreferences#########################################

class XmlmaterialPreferences(bpy.types.AddonPreferences):
    bl_idname = ADDON_NAME

    remote_texture_dir: bpy.props.StringProperty(
        name="Remote Texture Directory",
        description="Absolute directory on the cluster (Linux) with the image and IES files of the shaders. "
                    "When set, the XML refers to <directory>/<file name> (copy the files there); "
                    "when empty, the absolute paths of this computer are exported",
        default="",
    )  # type: ignore

    def draw(self, context):
        layout = self.layout
        layout.prop(self, "remote_texture_dir")

def ctx_preferences():
    """Blender preferences (bpy.context.preferences)."""
    return bpy.context.preferences

def preferences() -> XmlmaterialPreferences:
    """Preferences of this add-on."""
    return ctx_preferences().addons[ADDON_NAME].preferences

def register():
    bpy.utils.register_class(XmlmaterialPreferences)

def unregister():
    bpy.utils.unregister_class(XmlmaterialPreferences)
