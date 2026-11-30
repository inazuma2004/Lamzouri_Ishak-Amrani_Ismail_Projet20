@echo off
rem Lanceur de la commande incidents : le Python embarque de ce dossier, jamais celui du client.
setlocal
set "ICI=%~dp0"
rem Modele d'embedding livre avec l'application : aucun telechargement chez le client
set "HF_HOME=%ICI%hf"
set "HF_HUB_OFFLINE=1"
rem Pas de messages techniques de la bibliotheque d'embedding dans la console du client
set "HF_HUB_VERBOSITY=error"
set "TRANSFORMERS_VERBOSITY=error"
set "HF_HUB_DISABLE_PROGRESS_BARS=1"
set "TQDM_DISABLE=1"
"%ICI%python\python.exe" -m incidents_app %*
exit /b %ERRORLEVEL%
