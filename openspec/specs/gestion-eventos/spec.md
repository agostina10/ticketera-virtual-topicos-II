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

### Requirement: Preservación de propiedad histórica
El sistema MUST conservar la propiedad e historial de eventos de un organizador desactivado o no eliminable.

#### Scenario: Organizador con eventos
- **WHEN** un organizador con eventos asociados es desactivado
- **THEN** sus eventos preservan la referencia histórica y el organizador no puede administrarlos mientras siga inactivo

### Requirement: Eliminacion segura de eventos
El sistema MUST permitir al organizador eliminar solamente sus propios eventos sin compras historicas asociadas. El administrador MUST poder eliminar cualquier evento sin compras asociadas.

#### Scenario: Organizador elimina un evento propio
- **WHEN** el organizador solicita eliminar un evento propio sin compras
- **THEN** el sistema elimina el evento y su inventario de forma segura

#### Scenario: Organizador intenta eliminar un evento ajeno
- **WHEN** el organizador solicita eliminar un evento de otro organizador
- **THEN** el sistema rechaza la operacion sin realizar cambios

#### Scenario: Evento con compras historicas
- **WHEN** se solicita eliminar un evento con compras activas o devueltas
- **THEN** el sistema impide su eliminacion definitiva

### Requirement: Cancelacion administrativa de eventos
El sistema MUST permitir solamente al administrador cancelar eventos con compras asociadas, conservando el historial y realizando los reintegros correspondientes.

#### Scenario: Administrador cancela un evento
- **WHEN** el administrador confirma la cancelacion
- **THEN** el sistema bloquea nuevas ventas, reintegra las entradas activas y conserva el evento cancelado

#### Scenario: Organizador intenta cancelar un evento con compras
- **WHEN** un organizador solicita cancelar un evento con compras
- **THEN** el sistema rechaza la operacion
