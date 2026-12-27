"""Profile contours from the first visible hit of the render-level mesh."""
import json
import numpy as np
from mathutils import Vector


class Profile:
    def __init__(self, camera, scene, obj, path):
        traces = json.loads(path.read_text())
        frame = np.array(camera.data.view_frame(scene=scene))
        scale = scene.render.resolution_y/np.ptp(frame[:,1])
        transform = obj.matrix_world.inverted() @ camera.matrix_world.normalized()
        self.direction = transform.to_3x3() @ Vector((0,0,-1))
        self.origin = transform @ Vector((min(frame[:,0]), max(frame[:,1]), 0))
        self.u = transform.to_3x3() @ Vector((1/scale,0,0))
        self.v = transform.to_3x3() @ Vector((0,-1/scale,0))
        self.groups = {}
        self.rows = []
        self.weight = []
        targets = []
        for name,step,strength in [('nose',2,1.7),('brow',4,.25),('muzzle',4,.35)]:
            y,x = np.array(traces[name]).T
            rows = np.arange(y[0],y[-1]+1,step)
            self.groups[name] = slice(len(targets),len(targets)+len(rows))
            self.rows.extend(rows)
            targets.extend(np.interp(rows,y,x))
            self.weight.extend([strength]*len(rows))
        self.center = np.array([284.,276.])
        jaw = np.array(traces['jaw'])-self.center
        angles = np.mod(np.arctan2(jaw[:,1],jaw[:,0]),2*np.pi)
        a = np.radians(np.arange(100,181,4))
        assert np.all(np.diff(angles)<0) and angles[-1]<=min(a)<=max(a)<=angles[0]
        self.spokes = np.stack([np.cos(a),np.sin(a)],axis=1)
        self.groups['jaw'] = slice(len(targets),None)
        targets.extend(np.interp(a,angles[::-1],np.linalg.norm(jaw,axis=1)[::-1]))
        self.weight.extend([.8]*len(a))
        self.target = np.array(targets)
        self.weight = np.array(self.weight)
        self.r = np.arange(48,111,2)
        self.rays = [[self.origin+self.u*x+self.v*y for x,y in self.center+self.r[:,None]*d]
                     for d in self.spokes]

    def sample(self,s):
        # Search the outer boundary at each scanline, starting outside to catch undercuts.
        cast = s.ray_cast
        values = []
        for y in self.rows:
            p = self.origin+self.v*float(y)
            lo = next(x for x in range(422,335,-3) if cast(p+self.u*x,self.direction)[0])
            hi = lo+3.
            for _ in range(9):
                mid = (lo+hi)/2
                if cast(p+self.u*mid,self.direction)[0]:
                    lo = mid
                else:
                    hi = mid
            values.append((lo+hi)/2)
        # Neck and jaw overlap in projection. Track the steepest receding surface
        # with a soft peak so the estimate can slide between samples.
        for origins in self.rays:
            depth = []
            for p in origins:
                ok,hit,_,_ = cast(p,self.direction)
                assert ok
                depth.append((p-hit).length)
            gradient = np.maximum(np.convolve(depth,np.ones(4)/4,'valid')[1:]-
                                  np.convolve(depth,np.ones(4)/4,'valid')[:-1],0)
            values.append(np.average(self.r[2:-2],weights=gradient**4))
        return np.array(values)

    def report(self,previous,current):
        data = {}
        for name,sl in self.groups.items():
            def xy(t):
                if name=='jaw':
                    return self.center + self.spokes*t[sl,None]
                return np.column_stack((t[sl],self.rows[sl]))
            data[name] = dict(target=xy(self.target).tolist(),previous=xy(previous).tolist(),
                              fitted=xy(current).tolist(),mae=[float(np.mean(abs(t[sl]-self.target[sl])))
                                                            for t in (previous,current)])
        return data


def interpolate(a,b,f,paired):
    values = a+f*(b-a)
    if paired is not None:
        pairs = values[paired:].reshape(-1,2)
        signed = pairs[:,1]-pairs[:,0]
        pairs[:,0] = np.maximum(-signed,0)
        pairs[:,1] = np.maximum(signed,0)
    return values


def optimize(profile, evaluate, initial, start, matrix, residual, weight, paired=None, iterations=6):
    previous = profile.sample(evaluate(initial))
    def loss(d, contour):
        error = np.linalg.norm(residual+matrix@d,axis=1)
        gap = abs(contour-profile.target)
        def robust(x):
            return x*x-np.maximum(x-9,0)**2
        return weight@robust(error)+profile.weight@robust(gap)+130*(d@d)
    d = initial-start
    contour = previous
    for step in range(iterations):
        columns = []
        for i,value in enumerate(start+d):
            change = .065 if value<.5 else -.065
            test = start+d
            test[i] += change
            columns.append((profile.sample(evaluate(test))-contour)/change)
        J = np.array(columns).T
        # Reweight outliers, linearize the changing contours and bound all keys.
        e = np.linalg.norm(residual+matrix@d,axis=1)
        gap = abs(contour-profile.target)
        w = np.sqrt(np.r_[np.repeat(weight*9/np.maximum(e,9),2),
                          profile.weight*9/np.maximum(gap,9)])
        A = np.vstack((matrix.reshape(-1,len(d)),J))*w[:,None]
        b = np.r_[-residual.ravel(),profile.target-contour+J@d]*w
        proposal = d.copy()
        for _ in range(80):
            for i,col in enumerate(A.T[:paired]):
                grad = col@(A@proposal-b)+130*proposal[i]
                proposal[i] = np.clip(proposal[i]-grad/(col@col+130),-start[i],1-start[i])
            if paired is not None:
                # Solve each native pair on its two allowed axes, retaining the better fit.
                for i in range(paired,len(start),2):
                    pair = slice(i,i+2)
                    P = A[:,pair]
                    x = start[pair]
                    r = A@proposal-b-P@(proposal[pair]+x)
                    vals = np.clip((130*x-P.T@r)/((P*P).sum(axis=0)+130),0,1)
                    choices = np.diag(vals)
                    scores = ((choices@P.T+r)**2).sum(axis=1)+130*((choices-x)**2).sum(axis=1)
                    proposal[pair] = choices[scores.argmin()]-x
        for factor in (1.,.5,.25,.125):
            trial = interpolate(start+d,start+proposal,factor,paired)-start
            sample = profile.sample(evaluate(start+trial))
            if loss(trial,sample)<loss(d,contour):
                d,contour = trial,sample
                break
        else:
            break
        print('Profile iteration',step,loss(d,contour),flush=True)
    return d,profile.report(previous,contour)
