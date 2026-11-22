# Etapa I – Core

## Why

Se necesita desarrollar las funcionalidades principales de una plataforma de ticketera virtual, estableciendo la base del sistema para incorporar las funcionalidades de las etapas posteriores.

## What Changes

- Desarrollo del backend y las APIs.
- Autenticación de administradores, event owners y clientes.
- Gestión y publicación de eventos.
- Compra de entradas numeradas y no numeradas.
- Prevención de la doble venta de tickets mediante idempotencia y control de concurrencia.
- Elaboración de mockups de la plataforma.

## Capabilities

### New Capabilities

- `autenticacion`: autenticación de usuarios según su rol.
- `gestion-eventos`: creación y publicación de eventos.
- `compra-tickets`: compra de entradas numeradas y no numeradas, evitando ventas duplicadas.

### Modified Capabilities

Ninguna. Es la primera etapa del proyecto.

## Impact

La etapa comprende el desarrollo inicial del backend, las APIs y la persistencia de datos necesaria para gestionar usuarios, eventos y tickets.

Se utilizará Python y una arquitectura de microservicios, conforme a los requisitos técnicos del proyecto.