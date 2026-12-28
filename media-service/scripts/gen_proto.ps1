$ErrorActionPreference = "Stop"

$ServiceRoot = Resolve-Path (Join-Path $PSScriptRoot "..")
$RepoRoot = Resolve-Path (Join-Path $ServiceRoot "..")
$ProtoDir = Join-Path $RepoRoot "proto"
$OutDir = Join-Path $ServiceRoot "src\media_service\presentation\generated"

New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

Push-Location $ServiceRoot
try {
    uv run python -m grpc_tools.protoc `
        -I "$ProtoDir" `
        --python_out="$OutDir" `
        --pyi_out="$OutDir" `
        --grpc_python_out="$OutDir" `
        "$ProtoDir\media_service.proto"

    $GrpcFile = Join-Path $OutDir "media_service_pb2_grpc.py"
    $Content = Get-Content -Path $GrpcFile -Raw
    $Updated = $Content -replace '(?m)^import media_service_pb2 as ', 'from . import media_service_pb2 as '
    Set-Content -Path $GrpcFile -Value $Updated -NoNewline
    Write-Host "Generated Python gRPC stubs in $OutDir"
}
finally {
    Pop-Location
}
