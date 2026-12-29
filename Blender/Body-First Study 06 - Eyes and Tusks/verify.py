from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from attach import *

assert Path(bpy.data.filepath)==result
def snapshot():
    sc=bpy.context.scene
    body=sc.objects[head.name]
    arm=sc.objects[rig.name]
    return dict(bones=np.array([[np.array(b.matrix_basis),np.array(b.bone.matrix_local)] for b in arm.pose.bones]),
        cameras={o.name:(np.array(o.matrix_world),o.data.ortho_scale) for o in sc.objects if o.type=='CAMERA'},
        values={k.name:(k.value,coords(k.data)) for k in body.data.shape_keys.key_blocks})
before=snapshot()
report=dict(source=digest(start),donor=digest(donor),model=digest(result))
cams=maps()
geometry={}
for mode in ['REST','POSE']:
    rig.data.pose_position=mode
    sub.show_viewport=False
    geometry[mode]=points()
    guides=teeth_proxy()
    sub.levels=2
    p,f=mesh(head)
    geometry[mode+'2']=p
    skin=bvh(p,f[(p[f,2]>1.48).any(1)])
    report[mode]={}
    for suffix,s in cfg['sides'].items():
        eye,tooth=[scene.objects[s[k]] for k in ('eye','tusk')]
        assert eye.parent_bone=='eye.'+suffix and tooth.parent_bone=='jaw'
        q,t=body_coords(eye)
        center=q.mean(0)
        radius=np.linalg.norm(q-center,axis=1).max()
        margins=p[s['margins']]
        record=dict(lid_radial_mm=1000*(np.linalg.norm(margins-center,axis=1)-radius),
                    lower_cover_mm=1000*seat_clearance(skin,center,radius,100),
                    socket_contact_pairs=len(skin.overlap(bvh(q,t))))
        q,t=body_coords(tooth)
        tooth_tree=bvh(q,t)
        m=np.array(head.matrix_world.inverted()@tooth.matrix_world)
        rings=(coords(tooth.data.vertices)@m[:3,:3].T+m[:3,3]).reshape(-1,cfg['segments'],3)
        tip=rings[-1].mean(0)
        local=(q-m[:3,3])@np.linalg.inv(m[:3,:3]).T
        high=local[:,2]>=coords(tooth.data.vertices).reshape(len(rings),-1,3)[5,:,2].mean()
        contacts=skin.overlap(tooth_tree)
        contact_height=local[t[[b for a,b in contacts]],2].max()
        record.update(skin_pairs=len(contacts),highest_contact_fraction=contact_height/local[:,2].max(),
            exposed_clearance_mm=distances(skin,q[high]).min(),
            guide_pairs={k:len(v.overlap(tooth_tree)) for k,v in guides.items()},
            guide_min_mm={k:min(v.find_nearest(x)[3] for x in q)*1000 for k,v in guides.items()})
        if mode=='POSE':
            record['tip_errors']={v:np.linalg.norm(tip@cams[v][:3]+cams[v][3]-target) for v,target in s['targets'].items()}
        report[mode][suffix]=record
        print(mode,suffix,json.dumps(record,default=lambda o:o.tolist()),flush=True)
        assert record['lower_cover_mm']>0 and contacts and not any(record['guide_pairs'].values())
        assert record['exposed_clearance_mm']>0
head_name,rig_name=head.name,rig.name
bpy.ops.wm.open_mainfile(filepath=str(start),use_scripts=False)
head=bpy.context.scene.objects[head_name]
rig=bpy.context.scene.objects[rig_name]
after=snapshot()
assert np.allclose(before['bones'],after['bones'],atol=1e-6,rtol=0)
for group_name in ['values','cameras']:
    assert before[group_name].keys()==after[group_name].keys()
    for k,row in before[group_name].items():
        for a,b in zip(row,after[group_name][k]):
            assert np.allclose(a,b,atol=1e-6 if group_name=='cameras' else 0,rtol=0)
sub=head.modifiers['Head review subdivision']
for mode in ['REST','POSE']:
    rig.data.pose_position=mode
    sub.show_viewport=False
    assert np.array_equal(geometry[mode],points(head))
    sub.show_viewport=True
    sub.levels=2
    assert np.array_equal(geometry[mode+'2'],points(head))
report['unchanged']={k:len(v) for k,v in before.items()}
(dest/'checks.json').write_text(json.dumps(report,indent=2,default=lambda o:o.tolist()))
print('Verified',report['unchanged'])
