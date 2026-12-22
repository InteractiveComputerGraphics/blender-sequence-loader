import bpy
from bpy.app.handlers import persistent

# Blender only evaluates the driver of `BSEQ.frame` if something that it evaluates depends on the value. For a sequence that is hidden
# in the viewport or in renders this is not the case, as Blender does not know that `update_obj` needs the frame to load the file.
#
# To tell Blender about this dependency, each scene has a property (`BSEQ.frame_dependency`) with a driver that refers to the frames of
# all sequences. Scenes are always evaluated, so the frames are too. The value of the property itself is not used.

DATA_PATH = "BSEQ.frame_dependency"


def update_frame_dependencies():
    '''
    Creates, updates or removes the driver of each scene, so that it refers to all sequences. Does nothing if they are up to date.
    '''
    objs = {obj for obj in bpy.data.objects if obj.BSEQ.init}
    if objs:
        # Deleted sequences can remain in `bpy.data` until the file is saved (see `clean_unused_bseq_data`), so only use objects that are
        # in a collection. This is much faster than `obj.users_collection` for each object, as this function runs on every scene change.
        linked = set()
        for collection in [*bpy.data.collections, *(scene.collection for scene in bpy.data.scenes)]:
            linked.update(collection.objects)
        objs &= linked

    for scene in bpy.data.scenes:
        if not scene.is_editable:
            # Linked from another file
            continue

        fcurve = scene.animation_data.drivers.find(DATA_PATH) if scene.animation_data else None
        targets = [var.targets[0].id for var in fcurve.driver.variables] if fcurve else []
        if len(targets) == len(objs) and set(targets) == objs:
            continue

        if fcurve:
            scene.driver_remove(DATA_PATH)
        if not objs:
            continue

        driver = scene.driver_add(DATA_PATH).driver
        driver.type = "SUM"
        for obj in objs:
            var = driver.variables.new()
            var.targets[0].id = obj
            var.targets[0].data_path = "BSEQ.frame"


@persistent
def update_frame_dependencies_on_change(scene, depsgraph=None):
    if depsgraph is None or depsgraph.mode == "VIEWPORT":
        update_frame_dependencies()
