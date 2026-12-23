import bpy

# Blender only evaluates the driver of `BSEQ.frame` if something that it evaluates depends on the value. For a sequence that is hidden
# in the viewport or in renders this is not the case, as Blender does not know that `update_obj` needs the frame to load the file.
#
# To tell Blender about this dependency, each scene has a property (`BSEQ.frame_dependency`) with a driver that refers to the frames of
# all sequences in the scene. Scenes are always evaluated, so the frames are too. The value of the property itself is not used.

DATA_PATH = "BSEQ.frame_dependency"


def update_frame_dependencies(_=None, depsgraph=None):
    '''
    Creates, updates or removes the driver of each scene, so that it refers to all sequences in the scene.
    Does nothing if they are up to date. Also used as a handler that runs on every scene change.
    '''
    if depsgraph is not None and depsgraph.mode != "VIEWPORT":
        return

    for scene in bpy.data.scenes:
        if not scene.is_editable:
            # Linked from another file
            continue

        # Only the sequences of this scene, otherwise frame changes would also affect the sequences of other scenes
        objs = {obj for obj in scene.collection.all_objects if obj.BSEQ.init}
        fcurve = scene.animation_data.drivers.find(DATA_PATH) if scene.animation_data else None
        targets = {var.targets[0].id for var in fcurve.driver.variables} if fcurve else set()
        if targets == objs:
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


def initialize_drivers():
    '''
    Updates the drivers of the open file after the addon was enabled
    '''
    # If Blender evaluates the drivers while the addon is disabled, it marks them as invalid, because their properties do not exist.
    # It does not evaluate them again until the file is reopened or the driver is edited, so assign the expression again.
    drivers = [(obj, "BSEQ.frame") for obj in bpy.data.objects if obj.BSEQ.init]
    drivers += [(scene, DATA_PATH) for scene in bpy.data.scenes]
    for id, data_path in drivers:
        fcurve = id.animation_data.drivers.find(data_path) if id.animation_data else None
        if fcurve and id.is_editable and not fcurve.driver.is_valid:
            fcurve.driver.expression = fcurve.driver.expression

    update_frame_dependencies()
