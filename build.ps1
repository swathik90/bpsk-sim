# Build helper for Windows using Python-installed CMake
param(
    [switch]$Release,
    [string]$Pybind11Path = ""
)

$mode = if ($Release) { "Release" } else { "Debug" }
if (-not $Pybind11Path) {
    $py = python -c "import pybind11, os; print(os.path.join(os.path.dirname(pybind11.__file__), 'share', 'cmake', 'pybind11'))"
    $Pybind11Path = $py.Trim()
}

if (Test-Path build) {
    Write-Host "Removing existing build directory..."
    Remove-Item build -Recurse -Force
}
mkdir build | Out-Null
cd build
python -m cmake .. -DCMAKE_PREFIX_PATH="$Pybind11Path"
python -m cmake --build . --config $mode
