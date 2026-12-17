param([int]$Rate=0)
$ErrorActionPreference="Stop"
$root=(Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$tmp=(New-Item -Type Directory -Force -Path (Join-Path $root 'tmp/8min/speech')).FullName
$items=Get-Content (Join-Path $PSScriptRoot 'talk.json') -Raw -Encoding UTF8|ConvertFrom-Json
$voice=New-Object -ComObject SAPI.SpVoice
$voice.Voice=$voice.GetVoices('Language=804').Item(0)
$voice.Rate=$Rate
$fmt=New-Object -ComObject SAPI.SpAudioFormat
$fmt.Type=22
$times=@()
foreach($item in $items) {
   $wav=Join-Path $tmp ("speech"+$item.page+".wav")
   $stream=New-Object -ComObject SAPI.SpFileStream
   $stream.Format=$fmt
   $stream.Open($wav,3,$false)
   $voice.AudioOutputStream=$stream
   [void]$voice.Speak($item.talk,0)
   $stream.Close()
   $duration=[math]::Round(((Get-Item $wav).Length-44)/44100,1)
   $times+=[pscustomobject]@{page=$item.page;planned=$item.seconds;reference=$duration;gap=[math]::Round($item.seconds-$duration,1)}
}
$times|Format-Table -AutoSize
$duration=($times|Measure-Object -Property reference -Sum).Sum
Write-Output "$duration seconds"
[pscustomobject]@{voice=$voice.Voice.GetDescription();rate=$Rate;measured_speech_seconds=$duration;planned_seconds=($times|Measure-Object -Property planned -Sum).Sum;rows=$times}|ConvertTo-Json -Depth 5|Set-Content -Encoding utf8 (Join-Path $tmp 'timings.json')
