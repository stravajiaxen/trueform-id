from measure import *
import json
from grade import grade
mask=np.load(d/'masks.npz')
skin=mask['skin']
before=np.asarray(Image.open(prev/'Zoth Skin.png').convert('RGB'))
params_by_name=json.loads((d/'recipes.json').read_text())
params_by_name['Fitted']=json.loads((d/'trials.json').read_text())['Fitted']
for name,params in params_by_name.items():
    if name!='Fitted' and not (d/name/'Zoth Skin.png').exists():continue
    after=np.asarray(Image.open(d/name/'Zoth Skin.png').convert('RGB'))
    assert np.array_equal(before[~skin],after[~skin])
    predicted=before.astype('f')/255
    grade(predicted,skin,mask['head'],params['body'],params['head'])
    delta=np.abs(np.rint(predicted*255)-after)
    print(name, 'protected', (~skin).sum(),'max error',delta.max(),'above 1', (delta>1).sum())
    assert delta.max()<=1
