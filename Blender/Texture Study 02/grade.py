import numpy as np

def grade(rgb,skin,head,body_gain,head_gain):
    """Apply per-region RGB gains to an encoded float atlas in place."""
    assert rgb.shape==skin.shape+(3,) and head.shape==skin.shape
    assert skin.dtype==bool and np.all((head>=0)&(head<=1))
    for c,(a,b) in enumerate(zip(body_gain,head_gain)):
        gain=a+(b-a)*head
        np.multiply(rgb[:,:,c],gain,out=rgb[:,:,c],where=skin)
    np.clip(rgb,0,1,out=rgb)
