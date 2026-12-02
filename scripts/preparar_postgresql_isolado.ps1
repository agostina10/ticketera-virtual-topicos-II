$ErrorActionPreference = "Stop"

Write-Output "Este script no usa Docker ni modifica bases actuales."
Write-Output "Solicita a la administración PostgreSQL crear tres bases vacías:"
Write-Output "  ticketera_gateway_test"
Write-Output "  ticketera_catalogo_test"
Write-Output "  ticketera_ventas_test"
Write-Output ""
Write-Output "Otorgar USAGE y CREATE a un usuario de pruebas."
Write-Output "Luego cargar esos URLs en backend/.env.test."
Write-Output ""
Write-Output "Comandos administrativos de referencia:"
Write-Output 'CREATE DATABASE ticketera_gateway_test;'
Write-Output 'CREATE DATABASE ticketera_catalogo_test;'
Write-Output 'CREATE DATABASE ticketera_ventas_test;'
