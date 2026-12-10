"""Private real-scene fine-tuning with session-separated held-out photographs."""
import json
import shutil
import subprocess
import sys
from pathlib import Path
from ultralytics import YOLO

ROOT=Path(__file__).resolve().parent

def main():
    out=ROOT/'real_dataset_v1'
    if out.exists():raise RuntimeError('Dataset exists; do not overwrite an existing experiment')
    subprocess.run([sys.executable,str(ROOT/'generate_dataset.py'),'--output',str(out),'--train','200'],check=True)
    # Replace synthetic test with a wholly separate real recording session.
    for folder in (out/'images/test',out/'labels/test'):
        for p in folder.iterdir():p.unlink()
    records=json.loads((ROOT/'reviewed_real_labels.json').read_text())
    for p in sorted((ROOT/'captures/session_6e515c1a02d9').glob('*_raw.jpg')):
        records.append({'session':p.parent.name,'file':p.name,'split':'train','boxes_xyxy':[],
                        'annotation_source':'visual review: no target pillars'})
    counts={'train_real_unique':0,'test_real_unique':0}
    for row in records:
        split=row['split']; src=ROOT/'captures'/row['session']/row['file']
        labels=[]
        for x0,y0,x1,y1 in row['boxes_xyxy']:
            labels.append(f'0 {(x0+x1)/1920:.6f} {(y0+y1)/1080:.6f} {(x1-x0)/960:.6f} {(y1-y0)/540:.6f}')
        counts[split+'_real_unique']+=1
        for repeat in range(4 if split=='train' else 1):
            name=f"real_{row['session']}_{Path(row['file']).stem}_{repeat}"
            shutil.copyfile(src,out/'images'/split/(name+'.jpg'))
            (out/'labels'/split/(name+'.txt')).write_text('\n'.join(labels))
    (out/'real_provenance.json').write_text(json.dumps({'counts':counts,'reviewed_labels':records,
        'split_policy':'First approach and separate negative session for training; session 897bcca58416 held out. Validation is synthetic only.',
        'all_recovered_raw_images':354,'curation':'Subsample near-duplicate frames. Unselected raw frames remain archived, not labelled as negatives.',
        'repeat_policy':'Training real files repeated four times for sampling weight, not independent examples.'},indent=2))
    weights=ROOT/'runs/detect/runs/pillar_bootstrap_24/weights/best.pt'
    print('DATA_COUNTS',counts,flush=True)
    model=YOLO(str(weights))
    result=model.train(data=str(out/'data.yaml'),epochs=24,imgsz=640,batch=4,device=0,workers=2,
        project=str(ROOT/'runs_real'),name='pillar_real_v1',exist_ok=False,seed=405,patience=0,
        lr0=.001,optimizer='AdamW',cache=False,amp=True,mosaic=.3,close_mosaic=8,fliplr=.5)
    best=Path(result.save_dir)/'weights/best.pt'
    comparison={}
    for name,path in [('synthetic_baseline',weights),('real_finetuned',best)]:
        evaluated=YOLO(str(path))
        metrics=evaluated.val(data=str(out/'data.yaml'),split='test',imgsz=640,batch=4,device=0,
            workers=2,project=str(ROOT/'real_evaluation'),name=name,exist_ok=True,plots=True)
        comparison[name]={k:float(v) for k,v in metrics.results_dict.items()}
        if name=='real_finetuned':
            evaluated.predict(source=str(out/'images/test'),conf=.5,save=True,device=0,
                project=str(ROOT/'real_evaluation'),name='examples',exist_ok=True,verbose=False)
    (ROOT/'real_comparison.json').write_text(json.dumps({'comparison':comparison,'best_weights':str(best),
        'note':'Held-out session from the same venue/day; not proof of new-day performance or straight driving.'},indent=2))
    print('REAL_COMPARISON',json.dumps(comparison),flush=True)

if __name__=='__main__':main()
