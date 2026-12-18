param(
    [Parameter(Mandatory=$true)][ValidateSet('1','2')][string]$Race,
    [Parameter(Mandatory=$true)][ValidatePattern('^[a-zA-Z0-9_][a-zA-Z0-9_.-]*@[a-zA-Z0-9][a-zA-Z0-9.-]*$')][string]$Target,
    [ValidatePattern('^/dev/(ttyACM[0-9]+|serial/by-id/[A-Za-z0-9_.-]+)$')][string]$Port='/dev/ttyACM0',
    [switch]$Drive
)
$ErrorActionPreference='Stop'
Push-Location $PSScriptRoot
try {
    $options=@('-tt','-L','127.0.0.1:8783:127.0.0.1:8783','-o','ExitOnForwardFailure=yes',
        '-o','StrictHostKeyChecking=yes',
        '-o','ServerAliveInterval=5','-o','ServerAliveCountMax=2')
    $args83=' --web --headless --camera 0 --photo-interval 1 --output "$run"'
    $trim=''
    if ($Race -eq '1') {
        $wd='~/car83-competition-20261127'
        $logs='race_logs'
        $main='sbc/competition_run.py --unified --yolo-model models/screen_yolo26n_v2_focus24.pt'
        if ($Drive) { $args83+=" --drive --serial-port $port" }
    } else {
        $wd='~/free-competition2-20261204/precision_stop'
        $logs='precision_logs'
        $main='precision_run.py --weights runs_real/pillar_real_v1/weights/best.pt --slow-distance 8 --stop-distance 6'
        if ($Drive) {
            if ((Read-Host 'Front wheels straight at 1822 us? Type YES') -cne 'YES') { return }
            $trim='printf ''{"center_us":1822,"confirmed":true}\n'' > "$run/steering_trim.json"; '
            $args83+=' --experimental-ranging --trim "$run/steering_trim.json" --drive --serial '+$port
        }
    }
    if ($Drive -and (Read-Host 'Sound can trigger motion. Wheels raised and power cutoff accessible? Type YES') -cne 'YES') { return }
    $cmd='set -e; cd '+$wd+'; mkdir -p '+$logs+'; run=$(mktemp -d '+$logs+'/run_XXXXXX); echo "$run"; '+$trim+
        'PYTHONNOUSERSITE=1 OPENBLAS_NUM_THREADS=1 OPENCV_FOR_THREADS_NUM=1 ~/miniconda3/envs/car83-yolo26/bin/python -u '+
        $main+$args83+' 2>&1 | tee "$run/console.log"'
    Write-Host 'Authenticate with SSH. Wait for Open, then visit http://127.0.0.1:8783/ in Windows. Ctrl+C exits.'
    if ($PSVersionTable.PSVersion.Major -lt 7 -or $PSNativeCommandArgumentPassing -eq 'Legacy') {
        $cmd=$cmd.Replace('"','\"')
    }
    ssh @options $Target $cmd
    if ($LASTEXITCODE -ne 0) { throw "SSH session ended with code $LASTEXITCODE" }
} finally { Pop-Location }
