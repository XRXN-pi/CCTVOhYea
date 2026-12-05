$env:PYTHONPATH = "src"
$steps = @(
  "src/01_index_images.py",
  "src/02_detect_vehicles.py",
  "src/03_scraping/all.py",
  "src/03_scraping/build_cam_meta.py",
  "src/04_clean_join.py",
  "src/05_analysis/analysis.py"
)
foreach ($s in $steps) {
  Write-Host "== $s"
  python $s
  if ($LASTEXITCODE -ne 0) { throw "ล้มที่ $s" }
}