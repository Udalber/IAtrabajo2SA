"""
datos_bogota.py - Base de datos simulada del sistema de transporte masivo de Bogotá
Contiene paradas, rutas, obras y funciones helper para acceder a los datos.
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any

# ----- Tarifas 2026 (sistema integrado, TuLlave) -----
# Desde el 14-ene-2026 el Distrito y TransMilenio S.A. unifican la tarifa
# ordinaria en $3.550 para troncal (TransMilenio), TransMiZonal y TransMiCable.
# Referencias: https://bogota.gov.co/mi-ciudad/movilidad/tarifa-transmilenio-transmicable-y-transmizonal-2026-bogota
# https://www.transmilenio.gov.co/viaje-en-transmi/medios-de-pago/tarifas-del-sistema-transmilenio
# En el modelo, cada tramo lleva un débito de un pasaje; en la vida real los
# transbordos dentro de la ventana de integración pueden no generar un segundo cobro.
TARIFA_PASAJE_INTEGRADO_2026_COP = 3550

# ===== PARADAS (20+ paradas representativas de Bogotá) =====

PARADAS = {
    1: {
        'id': 1,
        'nombre': 'Suba',
        'latitud': 4.8581,
        'longitud': -74.0397,
        'zona': 'norte',
        'tipo': 'parada_alimentadora'
    },
    2: {
        'id': 2,
        'nombre': 'Calle 80',
        'latitud': 4.8233,
        'longitud': -74.0667,
        'zona': 'norte',
        'tipo': 'estacion_troncal'
    },
    3: {
        'id': 3,
        'nombre': 'Carrera 7 - 121',
        'latitud': 4.8100,
        'longitud': -74.0738,
        'zona': 'norte',
        'tipo': 'estacion_troncal'
    },
    4: {
        'id': 4,
        'nombre': 'Carrera 7 - 100',
        'latitud': 4.7950,
        'longitud': -74.0738,
        'zona': 'norte-centro',
        'tipo': 'estacion_troncal'
    },
    5: {
        'id': 5,
        'nombre': 'Carrera 7 - 50',
        'latitud': 4.7500,
        'longitud': -74.0738,
        'zona': 'centro',
        'tipo': 'estacion_troncal'
    },
    6: {
        'id': 6,
        'nombre': 'Centro Comercial',
        'latitud': 4.7200,
        'longitud': -74.0550,
        'zona': 'centro',
        'tipo': 'parada_zonal'
    },
    7: {
        'id': 7,
        'nombre': 'Calle 26',
        'latitud': 4.8150,
        'longitud': -74.1300,
        'zona': 'occidente',
        'tipo': 'estacion_troncal'
    },
    8: {
        'id': 8,
        'nombre': 'Carrera 40',
        'latitud': 4.8000,
        'longitud': -74.1150,
        'zona': 'occidente',
        'tipo': 'parada_alimentadora'
    },
    9: {
        'id': 9,
        'nombre': 'Primero de Mayo',
        'latitud': 4.7800,
        'longitud': -74.1100,
        'zona': 'occidente',
        'tipo': 'estacion_troncal'
    },
    10: {
        'id': 10,
        'nombre': 'Monserrate',
        'latitud': 4.6000,
        'longitud': -74.0400,
        'zona': 'sur',
        'tipo': 'parada_zonal'
    },
    11: {
        'id': 11,
        'nombre': 'Paradero Sur',
        'latitud': 4.5500,
        'longitud': -74.0800,
        'zona': 'sur',
        'tipo': 'estacion_troncal'
    },
    12: {
        'id': 12,
        'nombre': 'Kennedy',
        'latitud': 4.5700,
        'longitud': -74.1500,
        'zona': 'sur-occidente',
        'tipo': 'parada_alimentadora'
    },
    13: {
        'id': 13,
        'nombre': 'Portal Sur',
        'latitud': 4.5200,
        'longitud': -74.1600,
        'zona': 'sur',
        'tipo': 'estacion_troncal'
    },
    14: {
        'id': 14,
        'nombre': 'Avenida 68',
        'latitud': 4.8400,
        'longitud': -74.1900,
        'zona': 'occidente',
        'tipo': 'parada_zonal'
    },
    15: {
        'id': 15,
        'nombre': 'Paradero Norte',
        'latitud': 4.9200,
        'longitud': -74.0600,
        'zona': 'norte',
        'tipo': 'estacion_troncal'
    },
    16: {
        'id': 16,
        'nombre': 'Carrera 15 Centro',
        'latitud': 4.7100,
        'longitud': -74.0800,
        'zona': 'centro',
        'tipo': 'parada_zonal'
    },
    17: {
        'id': 17,
        'nombre': 'Calle 13',
        'latitud': 4.6900,
        'longitud': -74.0750,
        'zona': 'centro',
        'tipo': 'parada_zonal'
    },
    18: {
        'id': 18,
        'nombre': 'Estación Centrale',
        'latitud': 4.7000,
        'longitud': -74.1000,
        'zona': 'centro',
        'tipo': 'estacion_troncal'
    },
    19: {
        'id': 19,
        'nombre': 'Toberín',
        'latitud': 4.8750,
        'longitud': -74.0300,
        'zona': 'norte',
        'tipo': 'parada_alimentadora'
    },
    20: {
        'id': 20,
        'nombre': 'Usme',
        'latitud': 4.5000,
        'longitud': -74.1200,
        'zona': 'sur',
        'tipo': 'parada_alimentadora'
    },
}

# ===== RUTAS (15+ rutas: SITP zonales, alimentadoras, TransMilenio) =====

RUTAS = {
    101: {
        'id': 101,
        'nombre': 'Ruta SITP Zonal 101',
        'tipo': 'SITP_zonal',
        'parada_inicio': 1,
        'parada_destino': 2,
        'distancia_km': 3.5,
        'costo': TARIFA_PASAJE_INTEGRADO_2026_COP,
        'tiempo_minutos': 15,
        'horario_salida': '06:30',
        'ocupacion': 0.6,
        'velocidad_promedio': 14,  # km/h
    },
    102: {
        'id': 102,
        'nombre': 'Ruta SITP Zonal 102',
        'tipo': 'SITP_zonal',
        'parada_inicio': 1,
        'parada_destino': 3,
        'distancia_km': 4.2,
        'costo': TARIFA_PASAJE_INTEGRADO_2026_COP,
        'tiempo_minutos': 18,
        'horario_salida': '06:45',
        'ocupacion': 0.7,
        'velocidad_promedio': 14,
    },
    103: {
        'id': 103,
        'nombre': 'Ruta SITP Alimentadora 103',
        'tipo': 'SITP_alimentadora',
        'parada_inicio': 2,
        'parada_destino': 4,
        'distancia_km': 2.1,
        'costo': TARIFA_PASAJE_INTEGRADO_2026_COP,
        'tiempo_minutos': 10,
        'horario_salida': '07:00',
        'ocupacion': 0.8,
        'velocidad_promedio': 13,
    },
    'TM-K': {
        'id': 'TM-K',
        'nombre': 'TransMilenio Troncal K (Carrera 7)',
        'tipo': 'TransMilenio',
        'parada_inicio': 3,
        'parada_destino': 5,
        'distancia_km': 5.5,
        'costo': TARIFA_PASAJE_INTEGRADO_2026_COP,
        'tiempo_minutos': 12,
        'horario_salida': '06:40',
        'ocupacion': 0.85,
        'velocidad_promedio': 27,
    },
    'TM-A': {
        'id': 'TM-A',
        'nombre': 'TransMilenio Troncal A (Centro)',
        'tipo': 'TransMilenio',
        'parada_inicio': 4,
        'parada_destino': 6,
        'distancia_km': 7.0,
        'costo': TARIFA_PASAJE_INTEGRADO_2026_COP,
        'tiempo_minutos': 13,
        'horario_salida': '06:50',
        'ocupacion': 0.9,
        'velocidad_promedio': 32,
    },
    104: {
        'id': 104,
        'nombre': 'Ruta SITP Zonal 104',
        'tipo': 'SITP_zonal',
        'parada_inicio': 5,
        'parada_destino': 6,
        'distancia_km': 4.0,
        'costo': TARIFA_PASAJE_INTEGRADO_2026_COP,
        'tiempo_minutos': 20,
        'horario_salida': '07:10',
        'ocupacion': 0.75,
        'velocidad_promedio': 12,
    },
    'TM-C': {
        'id': 'TM-C',
        'nombre': 'TransMilenio Troncal C (Calle 26)',
        'tipo': 'TransMilenio',
        'parada_inicio': 7,
        'parada_destino': 9,
        'distancia_km': 6.0,
        'costo': TARIFA_PASAJE_INTEGRADO_2026_COP,
        'tiempo_minutos': 11,
        'horario_salida': '07:00',
        'ocupacion': 0.7,
        'velocidad_promedio': 33,
    },
    105: {
        'id': 105,
        'nombre': 'Ruta SITP Alimentadora 105',
        'tipo': 'SITP_alimentadora',
        'parada_inicio': 8,
        'parada_destino': 7,
        'distancia_km': 2.8,
        'costo': TARIFA_PASAJE_INTEGRADO_2026_COP,
        'tiempo_minutos': 12,
        'horario_salida': '06:50',
        'ocupacion': 0.65,
        'velocidad_promedio': 14,
    },
    'TM-G': {
        'id': 'TM-G',
        'nombre': 'TransMilenio Troncal G (Sur)',
        'tipo': 'TransMilenio',
        'parada_inicio': 10,
        'parada_destino': 11,
        'distancia_km': 8.5,
        'costo': TARIFA_PASAJE_INTEGRADO_2026_COP,
        'tiempo_minutos': 15,
        'horario_salida': '07:15',
        'ocupacion': 0.8,
        'velocidad_promedio': 34,
    },
    106: {
        'id': 106,
        'nombre': 'Ruta SITP Zonal 106',
        'tipo': 'SITP_zonal',
        'parada_inicio': 12,
        'parada_destino': 13,
        'distancia_km': 3.2,
        'costo': TARIFA_PASAJE_INTEGRADO_2026_COP,
        'tiempo_minutos': 16,
        'horario_salida': '07:20',
        'ocupacion': 0.7,
        'velocidad_promedio': 12,
    },
    107: {
        'id': 107,
        'nombre': 'Ruta SITP Zonal 107',
        'tipo': 'SITP_zonal',
        'parada_inicio': 15,
        'parada_destino': 2,
        'distancia_km': 5.0,
        'costo': TARIFA_PASAJE_INTEGRADO_2026_COP,
        'tiempo_minutos': 22,
        'horario_salida': '06:35',
        'ocupacion': 0.72,
        'velocidad_promedio': 14,
    },
    'TM-B': {
        'id': 'TM-B',
        'nombre': 'TransMilenio Troncal B (Novena)',
        'tipo': 'TransMilenio',
        'parada_inicio': 16,
        'parada_destino': 18,
        'distancia_km': 4.5,
        'costo': TARIFA_PASAJE_INTEGRADO_2026_COP,
        'tiempo_minutos': 10,
        'horario_salida': '07:05',
        'ocupacion': 0.82,
        'velocidad_promedio': 27,
    },
    108: {
        'id': 108,
        'nombre': 'Ruta SITP Complementaria 108',
        'tipo': 'SITP_complementaria',
        'parada_inicio': 19,
        'parada_destino': 15,
        'distancia_km': 2.5,
        'costo': TARIFA_PASAJE_INTEGRADO_2026_COP,
        'tiempo_minutos': 11,
        'horario_salida': '06:40',
        'ocupacion': 0.55,
        'velocidad_promedio': 14,
    },
}

# ===== OBRAS (3+ obras vigentes en 2026) =====

OBRAS = {
    1: {
        'id': 1,
        'nombre': 'Corredor Verde Séptima 121-119',
        'parada_bloqueada': 3,
        'fecha_inicio': '2026-03-30',
        'fecha_fin': '2026-10-30',
        'rutas_afectadas': ['TM-K', 102],
        'rutas_alternativas': ['TM-A', 'TM-B', 'TM-C'],
        'descripcion': 'Cierre de carrera 7 entre calles 121-119 por construcción 24/7',
        'impacto': 'Ruta TM-K desviada, usar alternativas'
    },
    2: {
        'id': 2,
        'nombre': 'Carrera 40 - Redes e Infraestructura',
        'parada_bloqueada': 8,
        'fecha_inicio': '2026-03-18',
        'fecha_fin': '2026-08-18',
        'rutas_afectadas': [105],
        'rutas_alternativas': [104, 'TM-C'],
        'descripcion': 'Cierre de carriles en carrera 40 por construcción de redes',
        'impacto': 'Ruta 105 con demora, considerar 104 o TM-C'
    },
    3: {
        'id': 3,
        'nombre': 'Avenida Primero de Mayo - Metro',
        'parada_bloqueada': 9,
        'fecha_inicio': '2026-03-15',
        'fecha_fin': '2026-06-15',
        'rutas_afectadas': ['TM-C'],
        'rutas_alternativas': ['TM-A', 104],
        'descripcion': 'Cierre por obras del Metro (alternancia N-S)',
        'impacto': 'TM-C reducida en horas pico'
    },
}

# ===== FUNCIONES HELPER =====

def obtener_parada(parada_id: int) -> Optional[Dict[str, Any]]:
    """Obtiene información de una parada por ID."""
    return PARADAS.get(parada_id)


def obtener_ruta(ruta_id) -> Optional[Dict[str, Any]]:
    """Obtiene información de una ruta por ID."""
    return RUTAS.get(ruta_id)


def obtener_obras_activas(fecha: str) -> List[Dict[str, Any]]:
    """
    Retorna lista de obras activas en una fecha dada (formato 'YYYY-MM-DD').
    """
    obras_activas = []
    fecha_obj = datetime.strptime(fecha, '%Y-%m-%d')
    
    for obra in OBRAS.values():
        fecha_inicio = datetime.strptime(obra['fecha_inicio'], '%Y-%m-%d')
        fecha_fin = datetime.strptime(obra['fecha_fin'], '%Y-%m-%d')
        
        if fecha_inicio <= fecha_obj <= fecha_fin:
            obras_activas.append(obra)
    
    return obras_activas


def obtener_rutas_alternativas(ruta_id, fecha: str) -> List:
    """
    Retorna rutas alternativas si una ruta está bloqueada por obra.
    """
    obras_activas = obtener_obras_activas(fecha)
    
    for obra in obras_activas:
        if ruta_id in obra['rutas_afectadas']:
            return obra['rutas_alternativas']
    
    return []


def obtener_todas_paradas() -> List[Dict[str, Any]]:
    """Retorna lista de todas las paradas."""
    return list(PARADAS.values())


def obtener_todas_rutas() -> List[Dict[str, Any]]:
    """Retorna lista de todas las rutas."""
    return list(RUTAS.values())


def obtener_paradas_por_zona(zona: str) -> List[Dict[str, Any]]:
    """Retorna paradas de una zona específica."""
    return [p for p in PARADAS.values() if p['zona'] == zona]


def obtener_rutas_conectan(parada_inicio: int, parada_destino: int) -> List[Dict[str, Any]]:
    """
    Retorna rutas que conectan directamente parada_inicio con parada_destino.
    """
    rutas_conexion = []
    for ruta in RUTAS.values():
        if ruta['parada_inicio'] == parada_inicio and ruta['parada_destino'] == parada_destino:
            rutas_conexion.append(ruta)
    return rutas_conexion


def obtener_parada_por_nombre(nombre: str) -> Optional[Dict[str, Any]]:
    """Busca una parada por nombre (búsqueda insensible a mayúsculas)."""
    nombre_lower = nombre.lower()
    for parada in PARADAS.values():
        if nombre_lower in parada['nombre'].lower():
            return parada
    return None


def simular_ocupacion_hora_pico(ruta_id, hora: str) -> float:
    """
    Simula ocupación de una ruta según la hora (aumenta entre 6:00-8:00).
    Retorna valor entre 0.0 y 1.0.
    """
    ruta = obtener_ruta(ruta_id)
    if not ruta:
        return 0.0
    
    ocupacion_base = ruta['ocupacion']
    hora_obj = datetime.strptime(hora, '%H:%M')
    hora_pico_inicio = datetime.strptime('06:00', '%H:%M')
    hora_pico_fin = datetime.strptime('08:00', '%H:%M')
    
    if hora_pico_inicio <= hora_obj <= hora_pico_fin:
        factor_pico = 1.15  # 15% de aumento en hora pico
        ocupacion_simulada = min(ocupacion_base * factor_pico, 0.99)
    else:
        ocupacion_simulada = ocupacion_base
    
    return ocupacion_simulada


# ===== DATOS DE EJEMPLO PARA PRUEBAS =====

CASOS_PRUEBA = {
    'caso_1_directo': {
        'punto_A': 1,
        'punto_B': 6,
        'fecha': '2026-03-30',
        'hora_salida': '06:45',
        'descripcion': 'Ruta directa Suba → Centro (sin transbordo si es posible)'
    },
    'caso_2_transbordo': {
        'punto_A': 1,
        'punto_B': 18,
        'fecha': '2026-03-30',
        'hora_salida': '06:30',
        'descripcion': 'Ruta con transbordo obligatorio (norte → centro)'
    },
    'caso_3_hora_pico': {
        'punto_A': 2,
        'punto_B': 5,
        'fecha': '2026-03-30',
        'hora_salida': '07:15',
        'descripcion': 'En hora pico, ocupación máxima, esperar buses'
    },
    'caso_4_obra': {
        'punto_A': 1,
        'punto_B': 5,
        'fecha': '2026-03-30',
        'hora_salida': '06:50',
        'descripcion': 'Obra Séptima 121-119 bloqueando, usar ruta alternativa'
    },
    'caso_5_sur': {
        'punto_A': 12,
        'punto_B': 13,
        'fecha': '2026-03-30',
        'hora_salida': '07:30',
        'descripcion': 'Ruta sur → sur (Kennedy → Portal Sur)'
    },
}

if __name__ == '__main__':
    # Pruebas básicas
    print("=== DATOS BOGOTÁ - PRUEBAS ===\n")
    
    print(f"Total paradas: {len(PARADAS)}")
    print(f"Total rutas: {len(RUTAS)}")
    print(f"Total obras: {len(OBRAS)}\n")
    
    print("Parada 1:", obtener_parada(1))
    print("Ruta 101:", obtener_ruta(101))
    
    fecha_test = '2026-03-30'
    obras_activas = obtener_obras_activas(fecha_test)
    print(f"\nObras activas en {fecha_test}: {len(obras_activas)}")
    for obra in obras_activas:
        print(f"  - {obra['nombre']}")
    
    print("\nRutas alternativas para TM-K:", obtener_rutas_alternativas('TM-K', fecha_test))
