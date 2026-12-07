param([string]$Nom,[string]$Prenom,[double]$Largeur,[ValidateSet("1","2","deux")][string]$Place)
$ErrorActionPreference="Stop"
if (!$Nom) { $Nom=Read-Host "Nom de famille" }
if (!$Prenom) { $Prenom=Read-Host "Prenom" }
if (!$Largeur) { $Largeur=[double]::Parse((Read-Host "Largeur en mm (65 a 150)").Replace(",","."),[cultureinfo]::InvariantCulture) }
if (!$Place) { $Place=Read-Host "Classement (1, 2 ou Entree pour les deux)" }
if (!$Place) { $Place="deux" }
if ($Place -notin "1","2","deux" -or $Largeur -lt 65 -or $Largeur -gt 150 -or !$Nom.Trim() -or !$Prenom.Trim()) { throw "Verifier la largeur, les noms et le classement." }
Add-Type -AssemblyName System.Drawing
Add-Type -Path "$PSScriptRoot\Medaille.cs" -ReferencedAssemblies System.Drawing
$id=($Prenom.Trim()+"_"+$Nom.Trim()) -replace '[^\p{L}\p{N}_-]','_'
$dir=Join-Path $PSScriptRoot ("STL_"+$id+"_"+(Get-Date -Format yyyyMMdd_HHmmss_fff))
New-Item -ItemType Directory -Path $dir | Out-Null
foreach ($r in 1,2) { if ($Place -eq "deux" -or $Place -eq "$r") { [Bad14]::Build($Nom.Trim(),$Prenom.Trim(),$Largeur,$r,(Join-Path $dir "Place_$r")) } }
Write-Host "Fichiers generes dans $dir"
