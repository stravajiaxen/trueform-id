"""Extract evaluated geometry, UVs and camera correspondences for the final texture pass."""
import numpy as np
from workflow import read


def export_projection(folder,body,rig,skin,tris,project,portraits,job):
    points,mesh=skin()
    mesh.calc_loop_triangles()
    loops=np.empty((len(tris),3),np.int32)
    mesh.loop_triangles.foreach_get("loops",loops.ravel())
    uv=np.empty((len(mesh.loops),2),np.float32)
    mesh.uv_layers.active.data.foreach_get("uv",uv.ravel())
    normals=np.empty_like(points,dtype=np.float32)
    mesh.vertices.foreach_get("normal",normals.ravel())
    normals=normals@np.linalg.inv(np.array(body.matrix_world)[:3,:3])
    normals/=np.maximum(np.linalg.norm(normals,axis=1,keepdims=True),1e-9)
    data=dict(p=points.astype("f"),n=normals.astype("f"),f=tris,uv=uv[loops],
              chin=points[5165,2],height=np.ptp(points[:,2]))
    targets=read(folder/"landmarks.json")["views"]
    bone_names={"shoulder":"upperarm01","elbow":"lowerarm01","wrist":"wrist","hip":"upperleg01","knee":"lowerleg01","ankle":"foot"}
    for slot in ["body-"+v for v in targets]+["head-"+v for v in portraits]:
        kind,v=slot.split("-")
        if kind=="body":
            def camera(p):
                return project(v,p)
            pairs=[]
            for key,target in targets[v].items():
                if "." not in key:
                    continue
                mark,side=key.split(".")
                if mark in bone_names:
                    joint=rig.pose.bones[bone_names[mark]+"."+side]
                    xy=camera(np.array(rig.matrix_world@joint.head))
                    pairs.append([*xy,*target[:2]])
        else:
            camera=portraits[v].project
            xy=camera(points[portraits[v].ids])
            pairs=np.column_stack((xy,portraits[v].target))
        origin=camera(np.zeros((1,3)))[0]
        axes=(camera(np.eye(3))-origin).T
        data[slot]=np.column_stack((axes,origin))
        data[slot+"-pins"]=np.asarray(pairs,dtype="f").reshape(-1,4)
    np.savez_compressed(folder/"projection-mesh.npz",**data)
