"""Make a minimal public display derivative; keep the original attachment ignored."""
import hashlib,json
from pathlib import Path
src=Path('deliverables/05_組員資料/sitl-px4-yushan-096-replay.json')
raw=src.read_bytes();data=json.loads(raw.decode('utf-8-sig'))
frames=[]
for f in data['frames']:
    q={k:f[k] for k in ['schema_version','run_id','source','input_mode','timestamp','simulation_time_s','active','started_at','last_observation_at','counts','site']}
    q['scanner']={k:v for k,v in f['scanner'].items() if k!='reason'}
    q['devices']=[{k:v for k,v in d.items() if k!='reason'} for d in f['devices']]
    q['provenance']={'origin':'gazebo','position_kind':'gnss','versions':{'link_prior':f['provenance']['versions']['link_prior']},'display_note':'組員回放；內容為嘉義場域，非檔名所述玉山；原版本註記目標會移動，補充靜止模型只供討論'}
    frames.append(q)
out={'schema_version':'1.0','kind':'ble-inventory-replay','frames':frames,'display_derivative':{'source_sha256':hashlib.sha256(raw).hexdigest(),'original_filename':src.name,'note':'只移除敘述與重複工程版本欄位；數值、時間、位置、品質與WGS84未改；沒有新增目標或真值'}}
p=Path('web/public/replays/team-chiayi.json');p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(out,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
print(f'{len(frames)} frames, {p.stat().st_size} bytes; SHA256 {hashlib.sha256(raw).hexdigest()}')
