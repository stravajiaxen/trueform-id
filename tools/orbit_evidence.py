"""Adapter from the current orbital solver to the shared experiment contract."""
from pathlib import Path
from experiment import Recorder, fingerprint, relative_artifact


class OrbitEvidence:
    def __init__(self, folder, blocks, opposites, upper, start, prior, source_files, bpy, views, scene):
        self.folder=folder
        self.blocks=blocks
        self.groups=[]
        paired={i for pair in opposites for i in pair}
        for i in range(len(blocks)):
            if i not in paired:
                self.groups.append((i,))
        self.groups.extend(tuple(pair) for pair in opposites)
        self.ids=[blocks[g[-1]].name if len(g)==1 else blocks[g[-1]].name+' / '+blocks[g[0]].name for g in self.groups]
        self.recorder=Recorder(folder,self.ids)
        self.definitions=[]
        for name,g in zip(self.ids,self.groups):
            def names(i): return [b.name for b in getattr(blocks[i],'blocks',[blocks[i]])]
            self.definitions.append(dict(id=name,name=name,active=True,unit='shape key weight',
                lower=-float(upper[g[0]]) if len(g)==2 else 0.,upper=float(upper[g[-1]]),
                initial=self.logical(start)[len(self.definitions)],
                regularization_reference=self.logical(prior)[len(self.definitions)],
                bindings={'negative':names(g[0]) if len(g)==2 else [],'positive':names(g[-1])},
                relationship='signed_exclusive' if len(g)==2 else 'linked' if len(names(g[0]))>1 else 'direct'))
        self.input=Path(bpy.data.filepath).resolve()
        ref=folder.parent/'Commanding Alignment'
        self.refs={v:relative_artifact(folder,ref/('Commanding crop.png' if v=='commanding' else 'Reference - '+v+'.png')) for v in views}
        self.provenance=dict(input_model=dict(path=relative_artifact(folder,self.input),**fingerprint(self.input)),
            inputs=[dict(path=relative_artifact(folder,p),**fingerprint(p)) for p in source_files],
            references={v:fingerprint(folder/p) for v,p in self.refs.items()},
            blender_version=bpy.app.version_string, cameras={v:dict(matrix_world=[list(r) for r in scene.objects[v].matrix_world],
                projection=scene.objects[v].data.type,ortho_scale=scene.objects[v].data.ortho_scale,
                shift_x=scene.objects[v].data.shift_x,shift_y=scene.objects[v].data.shift_y) for v in views},
            render=dict(resolution=[scene.render.resolution_x,scene.render.resolution_y],percentage=scene.render.resolution_percentage,
                pixel_aspect=[scene.render.pixel_aspect_x,scene.render.pixel_aspect_y]))

    def logical(self,t):
        return [float(t[g[-1]]-t[g[0]]) if len(g)==2 else float(t[g[0]]) for g in self.groups]

    def score(self,t,total,components,phase,**kwargs):
        return self.recorder.score(self.logical(t),total,components,phase,**kwargs)

    def finish(self, initial, solver_start, final_solver, accepted, actual_score, chosen, dest, report, marks, before, xy, curves, original, pairs, penalty, fixed, settings):
        from inspector.manifest import publish
        rec=self.recorder
        states={}; roles={}; by_eval={}
        def add(role,score,label,**artifacts):
            # Reuse a state when vector and objective measurement basis coincide.
            key=(tuple(score['parameters'].items()),score['source'])
            sid=by_eval.get(key)
            if sid is None:
                sid=role; by_eval[key]=sid
                states[sid]=rec.state(score,label,**artifacts)
            else:
                states[sid].update(artifacts)
            roles[role]=sid
            return sid
        add('initial',initial,'Prepared input',blend=relative_artifact(self.folder,self.input))
        add('solver_start',solver_start,'Solver starting configuration')
        add('numerical_best',rec.best,'Lowest recorded predicted objective')
        add('final_solver',final_solver,'Final solver configuration')
        if rec.best_feasible:
            add('best_feasible',rec.best_feasible,'Best checked control-mesh candidate')
        # Keep the actual saved geometry's measured score distinct from predicted scores.
        fit=add('accepted_fit',actual_score,'Accepted skin fit (attachments not finalized)',blend=relative_artifact(self.folder,dest))
        states[fit]['predicted_objective']=accepted['value']
        for p,value in zip(self.definitions,self.logical(chosen)):
            p['optimized']=value
        observations=[]
        for i,(m,b,a) in enumerate(zip(marks,before,xy)):
            group,view,name,vertex,target,weight=m
            observations.append(dict(id='landmark:'+str(i),kind='image_landmark',label=name,region=group,view=view,
                vertex=int(vertex),unit='px',target=list(map(float,target)),weight=float(weight),
                measurements={roles['initial']:b.tolist(),fit:a.tolist()}))
        for name,c in curves.items():
            for i,(row,old) in enumerate(zip(c,original[name])):
                observations.append(dict(id=f'rim:{name}:{i}',kind='horizontal_contour_sample',view='front' if name=='right' else name,
                    region='ear',label=name,unit='px',row=float(row[0]),target=float(row[1]),
                    weight=settings.get('rim_weights',{'side':.53,'front':.34,'right':.34,'commanding':.22})[name],
                    measurements={roles['initial']:float(old[2]),fit:float(row[2])}))
        metrics=[dict(name=k,initial=v[0],optimized=v[1],unit='px',kind='Recorded mean error') for k,v in report['errors'].items()]
        for v in ('front','commanding','side'):
            import math
            rows=[o for o in observations if o['kind']=='image_landmark' and o['view']==v]
            if rows:
                a,b=[sum(math.dist(o['target'],o['measurements'][s]) for o in rows)/len(rows) for s in (roles['initial'],fit)]
                metrics.append(dict(name=v,initial=a,optimized=b,unit='px',kind='Derived unweighted landmark mean',derived=True))
        end=rec.event('termination',phase='solver',reason='Completed five outer iterations and recovery',accepted_evaluation=accepted['evaluation'])
        manifest=dict(schema_version=2,name=self.folder.name,description='Orbital-family skin fit; attachments not finalized',
            algorithm='Robust bounded coordinate descent',status='Fit saved; finalization not performed',
            references=self.refs,landmark_grid=[501,585],states=states,state_roles=roles,default_state=fit,
            parameters=self.definitions,observations=observations,metrics=metrics,history_file='history.jsonl',
            objective=dict(id='orbit-weighted-huber-v1',direction='minimize',unit='weighted loss',
                definition='Sum of Huber-like losses on sqrt-weighted component residuals, plus quadratic regularization. Threshold 10; no half factor.',
                components=[dict(id=k,unit='weighted loss') for k in ('landmarks','relative_vectors','rims','regularization')],
                relative_pairs=[dict(first=i,second=j,weight=w) for i,j,w in pairs],
                penalties={k.name:float(p) for k,p in zip(self.blocks,penalty)},policy=settings.get('objective_policy'),
                basis='Predicted surface during search; evaluated surface for accepted measurement only'),
            provenance=self.provenance,configuration=settings,fixed_shape_keys=fixed,
            summary={'Initial objective':initial['value'],'Numerical best (predicted)':rec.best['value'],
                'Final solver objective (predicted)':final_solver['value'],'Accepted objective (predicted)':accepted['value'],
                'Accepted objective (evaluated mesh)':actual_score['value'],'Evaluations':rec.evaluations,
                'Recorded phase (s)':end['elapsed_s'],'Termination':end['reason']},started_at=rec.started_at,
            notes=['Validation covers new control-mesh crossings and normal reversals relative to the input; full printability not established.',
                'Initial model artifact is the input blend; extended-wrap mode changes an interface bound but not starting geometry.',
                'Saved skin fit can include attachments in their prior positions; no final model is claimed.',
                "Prepared input is identified; the preceding study's accepted model is not independently asserted as a parent state."])
        return publish(self.folder,manifest,artifact_root=self.folder.parent)
