"""Logical parameter contract, independent of Blender and solver algorithms.

Shape-key bindings are an adapter, not a required implementation for future
model families. An optimizer may still use independent response columns.
"""
import math


class ShapeKeyBindings:
    def __init__(self, definitions, keys=None):
        self.definitions = list(definitions)
        self.ids = [p['id'] for p in self.definitions]
        self.keys = keys
        if len(set(self.ids)) != len(self.ids):
            raise ValueError('Duplicate parameter ID')
        self.names = set()
        for p in self.definitions:
            lo, hi = p['lower'], p['upper']
            if not math.isfinite(lo) or not math.isfinite(hi) or lo > hi:
                raise ValueError('Invalid bounds: '+p['id'])
            b = p['bindings']
            if set(b) != {'positive','negative'} or not b['positive']:
                raise ValueError('Invalid bindings: '+p['id'])
            if lo < 0 and not b['negative']:
                raise ValueError('Negative bound requires negative binding: '+p['id'])
            for n in b['positive']+b['negative']:
                if n in self.names:
                    raise ValueError('Duplicate shape-key binding: '+n)
                self.names.add(n)

    def vector(self, values):
        if isinstance(values, dict):
            if set(values) != set(self.ids):
                raise ValueError('Parameter IDs mismatch')
            return {n:float(values[n]) for n in self.ids}
        values = list(values)
        if len(values) != len(self.ids):
            raise ValueError('Parameter vector length mismatch')
        return dict(zip(self.ids,map(float,values)))

    def expand(self, values, tolerance=1e-6):
        """Translate logical values to linked, mutually exclusive key values."""
        v = self.vector(values)
        result = {}
        for p in self.definitions:
            x = v[p['id']]
            if not math.isfinite(x) or x < p['lower']-tolerance or x > p['upper']+tolerance:
                raise ValueError('Out-of-bounds value: '+p['id'])
            for sign, names in p['bindings'].items():
                result.update({n:max(0.,x if sign=='positive' else -x) for n in names})
        return result

    def read(self, tolerance=1e-5):
        """Read a consistent logical vector; never silently average linked keys."""
        result = {}
        for p in self.definitions:
            def group(names):
                if not names:
                    return 0.
                values = [float(self.keys[n].value) for n in names]
                if any(not math.isfinite(x) or x < -tolerance or abs(x-values[0])>tolerance for x in values):
                    raise ValueError('Inconsistent linked keys: '+p['id'])
                return values[0]
            b = p['bindings']; pos, neg = group(b['positive']), group(b['negative'])
            if min(pos,neg)>tolerance:
                raise ValueError('Opposing keys simultaneously active: '+p['id'])
            result[p['id']] = pos-neg
        self.expand(result,tolerance)
        return result

    def apply(self, values):
        expected = self.expand(values)
        # All names and bounds are checked before mutations.
        keys = [(self.keys[n],v) for n,v in expected.items()]
        for key,value in keys:
            key.value=value

    def verify(self, values, fixed=None, tolerance=1e-5):
        expected=self.expand(values,tolerance)
        if self.names.intersection(fixed or {}):
            raise ValueError('Fixed key also appears as an active binding')
        for n,v in {**expected,**(fixed or {})}.items():
            actual=float(self.keys[n].value)
            if not math.isfinite(actual) or abs(actual-v)>tolerance:
                raise ValueError(f'Key {n}: expected {v}, got {actual}')


def column_definitions(blocks, opposites, upper, start, prior):
    """Preserve historical orbital response-column order and signed convention."""
    paired={i for pair in opposites for i in pair}
    groups=[(i,) for i in range(len(blocks)) if i not in paired]
    groups.extend(tuple(pair) for pair in opposites)
    def names(i):
        return [b.name for b in getattr(blocks[i],'blocks',[blocks[i]])]
    def logical(values):
        return [float(values[g[-1]]-values[g[0]]) if len(g)==2 else float(values[g[0]]) for g in groups]
    definitions=[]
    for i,g in enumerate(groups):
        name=blocks[g[-1]].name if len(g)==1 else blocks[g[-1]].name+' / '+blocks[g[0]].name
        definitions.append(dict(id=name,name=name,active=True,unit='shape key weight',
            lower=-float(upper[g[0]]) if len(g)==2 else 0.,upper=float(upper[g[-1]]),
            initial=logical(start)[i],regularization_reference=logical(prior)[i],
            bindings={'negative':names(g[0]) if len(g)==2 else [],'positive':names(g[-1])},
            relationship='signed_exclusive' if len(g)==2 else 'linked' if len(names(g[0]))>1 else 'direct'))
    ShapeKeyBindings(definitions)
    return definitions,logical
