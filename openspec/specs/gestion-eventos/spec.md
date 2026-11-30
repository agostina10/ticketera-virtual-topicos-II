# Gestión de eventos Specification

## Purpose

Define cómo los organizadores crean eventos y los publican únicamente cuando existe inventario disponible.

## Requirements

### Requirement: Creación de eventos
El sistema MUST permitir que los event owners
creen eventos.

#### Scenario: Crear un evento
- **WHEN** un event owner solicita crear un evento
- **THEN** el sistema registra el evento

### Requirement: Publicación de eventos
El sistema MUST permitir que los event owners publiquen eventos.

#### Scenario: Publicar un evento
- **WHEN** un event owner solicita publicar un evento
- **THEN** el sistema publica el evento para que los clientes puedan visualizarlo

#### Scenario: Publicar un evento con inventario disponible
- **WHEN** un event owner solicita publicar un evento con al menos un asiento disponible o una zona con disponibilidad
- **THEN** el sistema publica el evento para que los clientes puedan visualizarlo

#### Scenario: Intentar publicar un evento sin inventario disponible
- **WHEN** un event owner solicita publicar un evento sin asientos disponibles ni zonas con disponibilidad
- **THEN** el sistema rechaza la publicación y mantiene el evento en borrador
