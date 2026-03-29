# Sistema Inteligente de Enrutamiento en Transporte Masivo - Bogotá

**Tarea 2: Inteligencia Artificial Avanzada**  
**Algoritmo:** Simulated Annealing + Reglas Lógicas  
**Institución:** IBERO (Universidad de Iberoamérica)  
**Año:** 2026

---

## Descripción del Proyecto

Este sistema utiliza **Simulated Annealing** (metaheurística de búsqueda) para encontrar la **ruta óptima** en el sistema de transporte masivo de Bogotá (SITP/TransMilenio), minimizando una función objetivo que pondera:

- **40%**: Distancia recorrida (en km)
- **40%**: Costo del viaje (en pesos)
- **20%**: Penalización por llegar tarde (después de 08:00 AM)

### Características principales

✓ **Conocimiento mediante reglas IF-THEN** (7 reglas lógicas)  
✓ **Restricciones dinámicas** (obras, hora pico, capacidad, transbordo)  
✓ **Datos realistas de Bogotá** (20+ paradas, 15+ rutas SITP/TM, 3+ obras vigentes)  
✓ **Metaheurística robusta** (Simulated Annealing con enfriamiento gradual)  
✓ **Sin dependencias pesadas** (Python puro, sin ML libraries externas)

---

## Estructura del Proyecto

```
Inteliegencia_artificial/scripts/tarea2/
├── main.py                    # Punto de entrada (ejecutar esto)
├── datos_bogota.py
├── sa_algoritmo.py
├── reglas_logicas.py
├── restricciones.py
├── funciones_objetivo.py
├── utils.py
├── test_casos.py
├── resultados/
│   └── pruebas.txt           # Se genera al ejecutar main.py
├── IMPLEMENTACION_COMPLETADA.txt
└── README.md
```

Carpeta hermana `scripts/` puede contener otros proyectos o un `venv`; este paquete queda aislado en `tarea2/` para subir a Git sin mezclar archivos.

---

## Instalación y Ejecución

### Requisitos

- **Python 3.7+**
- Ninguna librería externa requerida (solo módulos estándar)

### Ejecutar el sistema

```bash
cd Inteliegencia_artificial/scripts/tarea2
python main.py
```

**Tiempo de ejecución:** ~2-5 segundos para 5 casos de uso.

### Ejecutar las pruebas

Desde la misma carpeta `tarea2`:

```bash
python test_casos.py
```

Ejecuta 15 pruebas unitarias que validan:
- Funciones auxiliares (distancia, conversión de hora)
- Función objetivo (Z)
- Restricciones
- Reglas lógicas
- Integración (SA + validación)

---

## Parámetros del Sistema

### Simulated Annealing

Configurables en `main.py`:

```python
params_SA = {
    'T_inicial': 100.0,        # Temperatura inicial
    'T_minima': 0.1,           # Temperatura mínima (criterio parada)
    'alpha': 0.95,             # Factor de enfriamiento (T := T * alpha)
    'iteraciones_por_temp': 50, # Iteraciones por nivel de temperatura
    'seed': 42,                # Seed para reproducibilidad
}
```

### Restricciones

- **Máximo 1 transbordo** (sistema Tullave: 2+ transbordes cuestan más)
- **Llegar antes 08:00 AM** (límite de hora pico)
- **Ocupación <= 0.8 en hora pico** (si no, esperar bus siguiente)
- **Rutas no bloqueadas por obras** (Séptima 121-119, etc.)
- **Punto A ≠ Punto B**

### Pesos de función objetivo

```
Z = 0.4 * distancia_km + 0.4 * costo_pesos + 0.2 * penalizacion_tiempo
```

Si `hora_llegada > 08:00`:  
  `penalizacion_tiempo = minutos_tarde * 0.5`  
Sino:  
  `penalizacion_tiempo = 0`

---

## Casos de Uso Implementados

### Caso 1: Ruta Directa
**Origen:** Suba → **Destino:** Centro Comercial  
**Hora:** 06:45 (antes de hora pico)  
**Esperado:** Ruta directa sin transbordo

### Caso 2: Con Transbordo Obligatorio
**Origen:** Suba → **Destino:** Estación Central  
**Hora:** 06:30  
**Esperado:** Cambio de ruta (ej. SITP → TransMilenio)

### Caso 3: Hora Pico
**Origen:** Calle 80 → **Destino:** Carrera 7 - 50  
**Hora:** 07:15 (en hora pico)  
**Esperado:** Ocupación alta, posible espera

### Caso 4: Obra Bloqueando
**Origen:** Suba → **Destino:** Carrera 7 - 50  
**Hora:** 06:50  
**Esperado:** Desvío (Séptima 121-119 bloqueada desde 2026-03-30)

### Caso 5: Ruta Sur
**Origen:** Kennedy → **Destino:** Portal Sur  
**Hora:** 07:30  
**Esperado:** Transporte en zona sur (menos congestionada)

---

## Reglas Lógicas (Base de Conocimiento)

Implementadas como reglas IF-THEN:

**R1:** `IF ruta bloqueada por obra THEN usar alternativa`  
**R2:** `IF hora_pico AND ocupacion > 0.8 THEN esperar_proximo_bus`  
**R3:** `IF num_transbordes > 1 THEN rechazar_solucion`  
**R4:** `IF hora_llegada > 08:00 THEN penalizar (minutos_tarde * 0.5)`  
**R5:** `IF distancia > 5km AND TM disponible THEN priorizar_TM`  
**R6:** `IF hora_pico AND transbordo THEN tiempo_transbordo += 7 min`  
**R7:** `IF ocupacion > 0.95 THEN bloquear_ruta`

---

## Algoritmo Simulated Annealing

### Pseudocódigo

```
1. Generar solución inicial (ruta directa o con transbordo)
2. T = T_inicial
3. mejor_solucion = sol_inicial, Z_mejor = calcular_Z(sol_inicial)

4. MIENTRAS T > T_minima:
     PARA k = 1 hasta iteraciones_por_temp:
       a) vecino = generar_vecino(sol_actual)
       b) delta_Z = Z_vecino - Z_actual
       c) SI delta_Z < 0 O random() < exp(-delta_Z/T):
            sol_actual = vecino
            SI Z_vecino < Z_mejor:
              mejor_sol = vecino, Z_mejor = Z_vecino
       d) historico_Z.append(Z_actual)
     T = T * alpha

5. Retornar mejor_sol
```

### Operadores de vecindario

- **Cambiar ruta:** Reemplazar una ruta por alternativa entre mismas paradas
- **Cambiar transbordo:** Modificar parada intermedia
- **Reordenar:** Cambiar orden de rutas (si aplica)

---

## Salida del Sistema

### Pantalla (stdout)

```
==============================================================================
SISTEMA INTELIGENTE DE ENRUTAMIENTO EN TRANSPORTE MASIVO
Bogotá - 2026
Algoritmo: Simulated Annealing con Reglas Lógicas
==============================================================================

Ejecutando 5 casos de uso...
──────────────────────────────────────────────────────────────────────────────

Ejecutando: Caso 1: Ruta Directa
Descripción: Ruta directa Suba → Centro (sin transbordo si es posible)
Procesando... (esto puede tomar unos segundos)
  ✓ Caso 1: Completado (Z=456.78)

[... más casos ...]

==============================================================================
RESULTADOS DETALLADOS
==============================================================================

CASO: Caso 1: Ruta Directa
──────────────────────────────────────────────────────────────────────────────
ORIGEN → DESTINO: Suba → Centro Comercial
Hora salida: 06:45
Hora llegada: 07:15
Estado factibilidad: ✓ FACTIBLE

──────────────────────────────────────────────────────────────────────────────
RUTA ÓPTIMA ENCONTRADA:
──────────────────────────────────────────────────────────────────────────────

  [1] Ruta 101 (SITP_zonal)
      Suba → Carrera 7 - 121
      Distancia: 3.5 km
      Costo: $1200
      Tiempo: 15 min
      Ocupación: 60%

MÉTRICAS DE LA SOLUCIÓN:
──────────────────────────────────────────────────────────────────────────────
Distancia total: 3.5 km
Costo total: $1,200
Tiempo total: 15 minutos
Número de transbordes: 0
Función objetivo (Z): 456.78

INFORMACIÓN SA:
──────────────────────────────────────────────────────────────────────────────
Iteraciones ejecutadas: 250
Mejora vs inicial: 15.3%

==============================================================================
```

### Archivo de resultados (`resultados/pruebas.txt`)

Contiene:
- Resumen de ejecución (casos exitosos, factibles)
- Detalle completo de cada caso
- Métricas y reporte de restricciones

---

## Interpretación de Resultados

### Función Objetivo (Z)

Menor Z = mejor solución.

| Z | Calidad (costos en COP ~2026) |
|---|---------|
| < 1600 | Excelente |
| 1600-2900 | Bueno |
| 2900-4200 | Aceptable |
| >= 4200 | Pobre |

Tarifa integrada de referencia en datos: **$3.550** desde enero 2026 (Distrito / TransMilenio).

### Factibilidad

Una solución es **factible** si:
- ✓ Máximo 1 transbordo
- ✓ Llega antes de 08:00 AM
- ✓ Ocupación <= 0.8 en hora pico (con espera si es necesario)
- ✓ No bloqueada por obras
- ✓ Punto A ≠ Punto B

Soluciones **no factibles** se marcan pero pueden indicar escasez de opciones válidas.

### Convergencia

Se espera que:
- Z disminuya en las primeras 100-150 iteraciones
- Temperatura se reduzca suavemente (factor 0.95)
- Mejora final vs inicial: **> 5%**

---

## Limitaciones y Extensiones Futuras

### Limitaciones actuales

- **Datos simulados** (no conecta API real de TransMilenio)
- **Red de paradas limitada** (20-30 paradas representativas, no todas de Bogotá)
- **Heurística simple** (solo distancia/tiempo para generar vecino)
- **Sin tráfico real** (ocupación simulada, no dinámico)
- **Un único usuario** (no considera otros viajeros)

### Posibles mejoras

1. **Integración API TransMilenio** (datos en tiempo real)
2. **Predicción de tráfico** (ML, históricos)
3. **Multiobjetivo** (Pareto, no solo Z única)
4. **Algoritmos híbridos** (SA + Genetic, SA + Ant Colony)
5. **Interfaz web/móvil** (REST API, app)
6. **Validación con usuarios reales** (A/B testing)

---

## Notas Técnicas

- **Reproducibilidad:** Usar seed=42 en SA para obtener mismos resultados
- **Mejor práctica:** Ejecutar main.py primero, luego test_casos.py para validar
- **Performance:** Sistema corre en < 5 segundos incluso con SA de 5000 iteraciones
- **Escalabilidad:** Puede extenderse a 100+ paradas sin cambio algorítmico

---

## Bibliografía Referenciada

- Benítez, R. (2014). *Inteligencia Artificial Avanzada*. Editorial UOC. 
  - Cap. 2: Lógica y representación del conocimiento
  - Cap. 3: Sistemas basados en reglas
  - Cap. 9: Técnicas heurísticas de búsqueda

- Bhargava, A. (2024). *Grokking Algorithms (2nd ed.)*. Manning Publications.
  - Algoritmos de búsqueda
  - Optimización de parámetros

---

## Autores

**Equipo de estudiantes – Tarea 2**  
Curso: Inteligencia Artificial Avanzada  
IBERO - 2026

---

## Licencia

Proyecto académico. Uso libre para propósitos educativos.

---

**Versión:** 1.0  
**Última actualización:** 2026-03-29
