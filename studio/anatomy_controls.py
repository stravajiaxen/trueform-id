"""MPFB image-only controls shared by the optimizer and response audit."""
WIDTHS=[
    ("torso","measure-shoulder-dist",False),("torso","torso-scale-depth",False),
    ("torso","measure-bust-circ",False),("torso","measure-waist-circ",False),
    ("hip","hip-scale-horiz",False),("hip","hip-scale-depth",False),
    # In the native rest pose horizontal arm scaling displaces the wrist.
    ("arms","upperarm-scale-vert",True),("arms","lowerarm-scale-vert",True),
    ("arms","upperarm-scale-depth",True),("arms","lowerarm-scale-depth",True),
    ("arms","measure-upperarm-circ",False),
    ("legs","measure-thigh-circ",False),("legs","measure-knee-circ",False),
    ("legs","measure-calf-circ",False),
    ("legs","upperleg-scale-horiz",True),("legs","lowerleg-scale-horiz",True),
    ("legs","upperleg-scale-depth",True),("legs","lowerleg-scale-depth",True)]

MUSCLES=[
    ("Chest","torso","torso-muscle-pectoral",False),("Upper back","torso","torso-muscle-dorsi",False),
    ("Deltoids","arms","upperarm-shoulder-muscle",True),("Upper arms","arms","upperarm-muscle",True),
    ("Forearms","arms","lowerarm-muscle",True),("Abdomen","stomach","stomach-tone",False),
    ("Pelvis tone","pelvis","pelvis-tone",False),("Glutes","buttocks","buttocks-volume",False),("Thighs","legs","upperleg-muscle",True),
    ("Calves","legs","lowerleg-muscle",True)]

FEET=[("Foot "+label,"feet","foot-scale-"+axis,True) for axis,label in
      (("horiz","width"),("depth","depth"))]


def structural_controls(segments):
    return segments+[dict(label="Skull "+label,section="head",name="head-scale-"+axis+"-decr-incr",
                          bilateral=False,bound=.65) for label,axis in
                     (("width","horiz"),("height","vert"),("depth","depth"))]
