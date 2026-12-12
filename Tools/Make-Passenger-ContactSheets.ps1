Add-Type -AssemblyName System.Drawing
$project = Split-Path $PSScriptRoot -Parent
$doc = Join-Path $project 'Documentation/Phase4-Assets/Characters'
$font = New-Object System.Drawing.Font('Segoe UI',18)
$small = New-Object System.Drawing.Font('Segoe UI',12)
$ink = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(32,48,60))
function Make-Sheet($output, $title, $files, $labels, $columns, $cellWidth, $cellHeight) {
    $rows = [int][Math]::Ceiling($files.Count / $columns)
    $image = New-Object System.Drawing.Bitmap(($columns*$cellWidth), (80+$rows*($cellHeight+36)))
    $g = [System.Drawing.Graphics]::FromImage($image)
    $g.Clear([System.Drawing.Color]::FromArgb(231,237,235))
    $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $g.DrawString($title,$font,$ink,20,18)
    for ($i=0; $i -lt $files.Count; $i++) {
        $x = ($i % $columns)*$cellWidth
        $y = 80+[int][Math]::Floor($i/$columns)*($cellHeight+36)
        $source = [System.Drawing.Image]::FromFile((Join-Path $doc $files[$i]))
        $g.DrawImage($source,$x,$y,$cellWidth,$cellHeight)
        $g.DrawString($labels[$i],$small,$ink,($x+12),($y+$cellHeight+5))
        $source.Dispose()
    }
    $image.Save((Join-Path $doc $output),[System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose(); $image.Dispose()
}
$files=@(); $labels=@()
foreach ($clip in @('idle','walk','sit')) {
    foreach ($view in @('front','side','back')) {
        $files += "feet-$clip-$view.png"
        $labels += "$($clip.ToUpper()) - $view"
    }
}
Make-Sheet 'feet-review.png' 'FEET REVIEW | 10 cm ground grid | Walk frame 16 / 61' $files $labels 3 500 375
Make-Sheet 'character-turnaround.png' 'CHR_Casual_01 | 1.3 m | 2,968 triangles | 18 bones' @('character-front.png','character-side.png','character-back.png') @('FRONT','SIDE','BACK') 3 500 500
Make-Sheet 'walk-review.png' 'WALK | in place | 2 seconds at 30 fps | external travel: 0.20 m/s' @('walk-1.png','walk-2.png','walk-3.png','walk-4.png','walk-5.png','walk-6.png') @('Frame 1','Frame 11','Frame 21','Frame 31','Frame 41','Frame 51') 3 400 486
$font.Dispose(); $small.Dispose(); $ink.Dispose()
