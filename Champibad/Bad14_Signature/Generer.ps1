param([string]$Nom,[string]$Prenom,[double]$Largeur,[ValidateSet("1","2","finaliste","deux")][string]$Place)
$ErrorActionPreference="Stop"
if (!$Place) { $Place=Read-Host "Modele (1, finaliste ou Entree pour les deux)" }
if (!$Place) { $Place="deux" }
if ($Place -eq "2") { $Place="finaliste" }
if ($Place -notin "1","finaliste","deux") { throw "Choisir 1, finaliste ou deux." }
$id="Finaliste"
if ($Place -ne "finaliste") {
    if (!$Nom) { $Nom=Read-Host "Nom du premier prix" }
    if (!$Prenom) { $Prenom=Read-Host "Prenom du premier prix" }
    if ([string]::IsNullOrWhiteSpace($Nom) -or [string]::IsNullOrWhiteSpace($Prenom)) { throw "Nom et prenom requis pour le premier prix." }
    $Nom=$Nom.Trim()
    $Prenom=$Prenom.Trim()
    $id=($Prenom+"_"+$Nom) -replace '[^\p{L}\p{N}_-]','_'
}
if (!$Largeur) { $Largeur=[double]::Parse((Read-Host "Largeur en mm (65 a 150)").Replace(",","."),[cultureinfo]::InvariantCulture) }
if (!($Largeur -ge 65 -and $Largeur -le 150)) { throw "La largeur doit etre comprise entre 65 et 150 mm." }
Add-Type -AssemblyName System.Drawing
Add-Type -Path "$PSScriptRoot\Medaille.cs" -ReferencedAssemblies System.Drawing
$dir=Join-Path $PSScriptRoot ("STL_"+$id+"_"+(Get-Date -Format yyyyMMdd_HHmmss_fff))
New-Item -ItemType Directory -Path $dir | Out-Null
if ($Place -ne "finaliste") { [Bad14]::Build($Nom,$Prenom,$Largeur,1,(Join-Path $dir "Premier")) }
if ($Place -ne "1") { [Bad14]::Build("","",$Largeur,2,(Join-Path $dir "Finaliste")) }
Write-Host "Fichiers generes dans $dir"
