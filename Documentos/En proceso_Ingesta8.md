# Pilot de 8 contratos (subset de LISTA_INGESTA_DIRECTORIOS.md)
/mnt/FDATA/F-DATA-PDF/ORGANIZADO_035_2008_CT_ANH_CARSON
/mnt/FDATA/F-DATA-PDF/ORGANIZADO_060_2005_CT_ANH_BGPCOL
/mnt/FDATA/F-DATA-PDF/ORGANIZADO_440_2020_CTI_ANH_UPTC
/mnt/FDATA/F-DATA-PDF/ORGANIZADO_535_2018_CT_ANH_SANDER
/mnt/FDATA/F-DATA-PDF/ORGANIZADO_214_2015_CT_ANH_LITHOSPERA
/mnt/FDATA/F-DATA-PDF/ORGANIZADO_481_2020_CVID_ANH_SGC_428_2020_CVM_ANH_SGC
/mnt/FDATA/F-DATA-PDF/ORGANIZADO_086_2007_CTI_ANH_UNAL
/mnt/FDATA/F-DATA-PDF/CBM


Voy a verificar el estado actual del piloto y calcular una ETA basada en el volumen real de pilot_contracts.txt y el ritmo observado en el log.

Sí, te puedes desconectar del SSH y el piloto seguirá corriendo.

Verificación actual:

PID 2843025 está activo.
Está desacoplado de la sesión (PPID=1, TTY=?), o sea quedó como proceso de fondo real (setsid + nohup).
No está ejecutando toda la lista completa, está ejecutando el piloto de 8 contratos (pilot_contracts.txt), no los 26/25 únicos de LISTA_INGESTA_DIRECTORIOS.md.

Tiempo estimado del piloto (8 contratos):

Volumen estimado del piloto: ~22,660 archivos (según conteos del dry-run previo).
Con el ritmo actual (~1 archivo cada ~3s en este script secuencial), el total cae en ~19 horas base, más overhead.
Estimación realista: 20 a 24 horas desde el inicio.
Como inició a 2026-02-17T00:31:01+00 (line 0), debería terminar aproximadamente entre 2026-02-17 20:30 UTC y 2026-02-18 00:30 UTC.
Para revisar al reconectar:

ps -p 2843025 -o pid,stat,etime,cmd
piloto_run_20260217_003101.log