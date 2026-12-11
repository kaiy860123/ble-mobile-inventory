"""Generate field-level JSON Schema; converter also enforces time/SPD semantics."""
import json
from pathlib import Path
number={'type':'number'}
def obj(properties,required=None):return {'type':'object','properties':properties,'required':required or list(properties),'additionalProperties':False}
defs={}
for mode in ['raw','replay']:
    state='state_t_s' if mode=='raw' else 'state_at'
    update='last_update_t_s' if mode=='raw' else 'last_update_at'
    at='at_t_s' if mode=='raw' else 'at'
    defs['tracking_'+mode]=obj({'model':{'type':'string','minLength':1,'maxLength':128},
        'phase':{'enum':['updated','predicted','lost']},state:{'type':'number','minimum':0},update:{'type':'number','minimum':0},
        'prediction_horizon_s':{'type':'number','exclusiveMinimum':0,'maximum':300},
        'velocity_mps':{'type':'array','items':number,'minItems':2,'maxItems':2}})
    defs['uncertainty_'+mode]=obj({'kind':{'const':'gaussian_xy_covariance'},'probability':{'type':'number','minimum':.5,'maximum':.999},
        'frame_id':{'type':'string','minLength':1,'maxLength':64},at:{'type':'number','minimum':0},
        'covariance_xy_m2':{'type':'array','minItems':2,'maxItems':2,'items':{'type':'array','minItems':2,'maxItems':2,'items':{'type':'number','minimum':-1e12,'maximum':1e12}}},
        'method':{'type':'string','minLength':1,'maxLength':128},'calibration':{'enum':['model_only','validated_simulation']}})
    defs['target_extension_'+mode]=obj({'tracking':{'$ref':'#/$defs/tracking_'+mode},'uncertainty':{'anyOf':[{'$ref':'#/$defs/uncertainty_'+mode},{'type':'null'}]}})
schema={'$schema':'https://json-schema.org/draft/2020-12/schema','$id':'https://kaiy860123.github.io/ble-mobile-inventory/contracts/moving-target-extension.schema.json',
        'title':'moving-target-uncertainty-v1 field schema',
        'description':'Raw target extension by default; replay definition available. Check cross-field epochs, frame, SPD and history with converter/validator as well.',
        '$ref':'#/$defs/target_extension_raw','$defs':defs}
Path('src/contracts/moving-target-extension.schema.json').write_text(json.dumps(schema,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('Generated moving-target extension schema')
