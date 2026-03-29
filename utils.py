import math
from datetime import datetime, timedelta
from typing import Tuple


def distancia_euclidiana(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calcula distancia aproximada en km entre dos coordenadas usando fórmula de Haversine.
    Lat/lon en grados decimales.
    """
    R = 6371  # Radio de la Tierra en km
    
    lat1_rad = math.radians(lat1)
    lon1_rad = math.radians(lon1)
    lat2_rad = math.radians(lat2)
    lon2_rad = math.radians(lon2)
    
    dlat = lat2_rad - lat1_rad
    dlon = lon2_rad - lon1_rad
    
    a = math.sin(dlat / 2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon / 2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    
    distancia = R * c
    return round(distancia, 2)


def tiempo_viaje(distancia_km: float, tipo_ruta: str) -> float:
    """
    Estima tiempo de viaje en minutos según distancia y tipo de ruta.
    Velocidades promedio:
      - SITP_zonal: 12 km/h
      - SITP_alimentadora: 13 km/h
      - SITP_complementaria: 12 km/h
      - TransMilenio: 28 km/h (más rápido)
    """
    velocidades = {
        'SITP_zonal': 12,
        'SITP_alimentadora': 13,
        'SITP_complementaria': 12,
        'TransMilenio': 28,
    }
    
    velocidad = velocidades.get(tipo_ruta, 12)
    tiempo_minutos = (distancia_km / velocidad) * 60
    
    return round(tiempo_minutos, 1)


def hora_a_minutos(hora_str: str) -> int:
    """
    Convierte hora formato 'HH:MM' a minutos desde medianoche.
    Ejemplo: '06:45' → 405 minutos
    """
    partes = hora_str.split(':')
    horas = int(partes[0])
    minutos = int(partes[1])
    return horas * 60 + minutos


def minutos_a_hora(minutos: int) -> str:
    """
    Convierte minutos desde medianoche a formato 'HH:MM'.
    Ejemplo: 405 → '06:45'
    """
    horas = minutos // 60
    mins = minutos % 60
    return f"{horas:02d}:{mins:02d}"


def sumar_minutos_a_hora(hora_str: str, minutos_suma: int) -> str:
    """
    Suma minutos a una hora y retorna resultado en formato 'HH:MM'.
    Ejemplo: '06:45' + 35 min → '07:20'
    """
    minutos_totales = hora_a_minutos(hora_str) + minutos_suma
    
    # Manejar caso de paso a día siguiente
    if minutos_totales >= 1440:
        minutos_totales -= 1440
    
    return minutos_a_hora(minutos_totales)


def calcular_diferencia_horas(hora1: str, hora2: str) -> int:
    """
    Calcula diferencia en minutos entre dos horas (hora1 - hora2).
    Ambas en formato 'HH:MM'.
    """
    min1 = hora_a_minutos(hora1)
    min2 = hora_a_minutos(hora2)
    return min1 - min2


def es_hora_pico(hora_str: str) -> bool:
    """
    Retorna True si la hora está dentro de hora pico [06:00, 08:00].
    """
    minutos = hora_a_minutos(hora_str)
    hora_pico_inicio = hora_a_minutos('06:00')
    hora_pico_fin = hora_a_minutos('08:00')
    
    return hora_pico_inicio <= minutos <= hora_pico_fin


def minutos_despues_de_limite(hora_llegada: str, hora_limite: str = '08:00') -> int:
    """
    Retorna cuántos minutos después del límite se llega.
    Si llega antes, retorna 0.
    Ejemplo: hora_llegada='08:15', límite='08:00' → 15 minutos
    """
    min_llegada = hora_a_minutos(hora_llegada)
    min_limite = hora_a_minutos(hora_limite)
    
    if min_llegada <= min_limite:
        return 0
    else:
        return min_llegada - min_limite


def calcular_ocupacion_dinamica(ocupacion_base: float, hora: str, 
                                 factor_pico: float = 1.15) -> float:
    """
    Calcula ocupación dinámica según hora del día.
    En hora pico [06:00-08:00], multiplica por factor_pico.
    Retorna valor entre 0.0 y 1.0.
    """
    if es_hora_pico(hora):
        ocupacion = ocupacion_base * factor_pico
    else:
        ocupacion = ocupacion_base
    
    return min(ocupacion, 0.99)


def puede_subir_en_hora_pico(ocupacion: float, ocupacion_max: float = 0.8) -> bool:
    """
    Determina si se puede subir en un bus durante hora pico.
    Retorna False si ocupación > ocupacion_max (debe esperar).
    """
    return ocupacion <= ocupacion_max


def cuantos_buses_esperar(ocupacion: float, ocupacion_max: float = 0.8, 
                          ocupacion_siguiente: float = 0.65) -> int:
    """
    Simula cuántos buses dejar pasar en hora pico.
    - Si ocupación actual > 0.8: esperar 1-2 buses
    - Si ocupación siguiente > 0.8: esperar otro
    Retorna número de buses a esperar.
    """
    buses_esperar = 0
    
    if ocupacion > ocupacion_max:
        buses_esperar = 1
        if ocupacion_siguiente > ocupacion_max:
            buses_esperar = 2
    
    return buses_esperar


def tiempo_transbordo_espera(tiempo_espera_nominal: float = 10, 
                             es_hora_pico: bool = False) -> float:
    """
    Calcula tiempo de espera en transbordo.
    En hora pico, agrega 5-10 minutos extras.
    Retorna tiempo en minutos.
    """
    if es_hora_pico:
        tiempo_espera = tiempo_espera_nominal + 7  # Aumenta 7 minutos en hora pico
    else:
        tiempo_espera = tiempo_espera_nominal
    
    return tiempo_espera


def es_fecha_valida(fecha_str: str) -> bool:
    """
    Verifica si una fecha en formato 'YYYY-MM-DD' es válida.
    """
    try:
        datetime.strptime(fecha_str, '%Y-%m-%d')
        return True
    except ValueError:
        return False


def fecha_esta_dentro_rango(fecha: str, fecha_inicio: str, fecha_fin: str) -> bool:
    """
    Verifica si fecha está dentro del rango [fecha_inicio, fecha_fin].
    Todas en formato 'YYYY-MM-DD'.
    """
    fecha_obj = datetime.strptime(fecha, '%Y-%m-%d')
    inicio_obj = datetime.strptime(fecha_inicio, '%Y-%m-%d')
    fin_obj = datetime.strptime(fecha_fin, '%Y-%m-%d')
    
    return inicio_obj <= fecha_obj <= fin_obj


def redondear(valor: float, decimales: int = 2) -> float:
    """Redondea un valor a N decimales."""
    return round(valor, decimales)


def formato_moneda(valor: float) -> str:
    """Formatea valor en pesos colombianos."""
    return f"${valor:,.0f}"


def formato_distancia(valor_km: float) -> str:
    """Formatea distancia con unidad."""
    return f"{valor_km} km"


def formato_tiempo(minutos: int) -> str:
    """Formatea tiempo en minutos legible."""
    horas = minutos // 60
    mins = minutos % 60
    
    if horas > 0:
        return f"{horas}h {mins}m"
    else:
        return f"{mins}m"
