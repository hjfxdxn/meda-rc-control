"""Bounded closed-loop smoke run using real YOLO inference and virtual devices only."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import time
import urllib.request


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model',required=True)
    parser.add_argument('--seconds',type=float,default=180)
    parser.add_argument('--output',type=Path,default=Path('snapshots/sim-smoke'))
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    root=Path(__file__).parent
    url='http://127.0.0.1:18765'
    server_log=(args.output/'server.log').open('w')
    runner_log=(args.output/'runner.log').open('w')
    server=subprocess.Popen([sys.executable,str(root/'simulator_server.py'),'--port','18765',
                             '--command-port','18766'],stdout=server_log,stderr=subprocess.STDOUT)
    runner=None
    samples=[]
    def get(path):
        with urllib.request.urlopen(url+path,timeout=2) as response:
            return json.load(response)
    try:
        for _ in range(100):
            try:
                token=get('/session')['token']
                break
            except OSError:
                if server.poll() is not None:
                    raise RuntimeError('Simulator server failed; inspect server.log')
                time.sleep(.1)
        else:
            raise TimeoutError('Simulator server startup')
        runner=subprocess.Popen([sys.executable,str(root/'competition_sim.py'),'--headless',
            '--server',url,'--simulator','127.0.0.1:18766','--yolo-model',args.model,
            '--max-seconds',str(args.seconds),'--stall-seconds','15','--output',str(args.output)],stdout=runner_log,stderr=subprocess.STDOUT)
        deadline=time.monotonic()+args.seconds+45
        sound=False
        signal_since=None
        green_sent=False
        while runner.poll() is None and time.monotonic()<deadline:
            state=get('/state')
            state.pop('trail',None)
            samples.append(state)
            if state['state']=='WAIT_SOUND' and not sound:
                request=urllib.request.Request(url+'/action',method='POST',
                    headers={'Content-Type':'application/json','X-Simulator-Token':token},
                    data=b'{"action":"sound"}')
                with urllib.request.urlopen(request,timeout=2) as response:
                    response.read()
                sound=True
            journal=args.output/'simulation.jsonl'
            if journal.exists():
                lines=journal.read_text().splitlines()
                latest=json.loads(lines[-1]) if lines else {}
                if latest.get('reason')=='SIGNAL':
                    signal_since=signal_since or time.monotonic()
                    if not green_sent and time.monotonic()-signal_since>=3:
                        request=urllib.request.Request(url+'/action',method='POST',
                            headers={'Content-Type':'application/json','X-Simulator-Token':token},
                            data=b'{"action":"light","value":"traffic_green"}')
                        with urllib.request.urlopen(request,timeout=2) as response:
                            response.read()
                        green_sent=True
            time.sleep(.2)
        if runner.poll() is None:
            runner.terminate()
            runner.wait(timeout=10)
            raise TimeoutError('Bounded simulation exceeded deadline')
        lines=(args.output/'simulation.jsonl').read_text().splitlines()
        latest=json.loads(lines[-1]) if lines else {}
        result=dict(exit_code=runner.returncode,sound_sent=sound,green_sent=green_sent,
                    last_decision=latest.get('reason'),reached_finish=str(latest.get('reason','')).startswith('FINISHED'),samples=len(samples),
                    max_distance=max((s['distance'] for s in samples),default=0),
                    states=sorted({s['state'] for s in samples}),
                    final=get('/state'))
        (args.output/'vehicle.json').write_text(json.dumps(samples,indent=2))
        (args.output/'summary.json').write_text(json.dumps(result,indent=2))
        print(json.dumps({k:v for k,v in result.items() if k!='final'},indent=2),flush=True)
        if runner.returncode:
            raise RuntimeError('Simulation runner failed; inspect runner.log')
    finally:
        if runner is not None and runner.poll() is None:
            runner.terminate()
            runner.wait(timeout=10)
        server.terminate()
        server.wait(timeout=10)
        server_log.close()
        runner_log.close()


if __name__=='__main__':
    main()
