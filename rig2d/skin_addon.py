"""Full linear blend skinning service using hierarchical bone matrices."""
from math import isfinite
from .core import Rig, Skin, mul

class SkinAddon:
    def start(self, context):
        self.call = context.services["call"]
        context.services["publish"]("skin.deform", self.deform)

    def deform(self, rig, skin, pose=None):
        if not isinstance(rig, Rig) or not isinstance(skin, Skin):
            raise TypeError("expected Rig and Skin")
        skin.validate(rig)
        world = self.call("skeleton.world_pose", rig, pose or {})
        matrices = {n: mul(world[n], rig.bind_inverse[n]) for n in rig.order}
        groups = {}
        for i, vertex in enumerate(skin.vertices):
            total = sum(w for _, w in vertex.weights)
            for bone, weight in vertex.weights:
                groups.setdefault(bone, []).append((i, vertex.point, weight / total))
        output = [[0., 0.] for _ in skin.vertices]
        for bone, entries in groups.items():
            m = matrices[bone]
            points = self.call("mesh.affine", [e[1] for e in entries],
                               (m[0],m[3],m[1],m[4],m[2],m[5]))
            for (i, _, weight), (x, y) in zip(entries, points):
                if not isfinite(x) or not isfinite(y):
                    raise ValueError("nonfinite deformation")
                output[i][0] += x * weight
                output[i][1] += y * weight
        return [tuple(p) for p in output]

    def stop(self):
        self.call = None
