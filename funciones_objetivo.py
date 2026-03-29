from typing import Dict, Any, List
from utils import minutos_despues_de_limite
from datos_bogota import TARIFA_PASAJE_INTEGRADO_2026_COP



def calcular_Z(solucion: Dict[str, Any], 
               w1: float = 0.4, 
               w2: float = 0.4, 
               w3: float = 0.2) -> float:
    """
    Calcula la función objetivo Z (a minimizar).
    
    Fórmula:
    Z = w1 * distancia_total_km + w2 * costo_total + w3 * penalizacion_tiempo
    
    Donde:
      - w1 = 0.4 (peso de distancia, 40%)
      - w2 = 0.4 (peso de costo, 40%)
      - w3 = 0.2 (peso de penalización por tiempo, 20%)
    
    Args:
        solucion: Dict con distancia_total_km, costo_total, hora_llegada
        w1, w2, w3: Pesos de cada componente (deben sumar 1.0)
    
    Returns:
        Valor Z (menor es mejor)
    """
    distancia = solucion.get('distancia_total_km', 0)
    costo = solucion.get('costo_total', 0)
    hora_llegada = solucion.get('hora_llegada', '08:00')
    
    # Calcular penalización por tiempo
    penalizacion = calcular_penalizacion_tiempo(hora_llegada)
    
    # Fórmula Z
    Z = w1 * distancia + w2 * costo + w3 * penalizacion
    
    return round(Z, 2)


def calcular_penalizacion_tiempo(hora_llegada: str, hora_limite: str = '08:00') -> float:
    """
    Calcula penalización por tiempo.
    
    Fórmula:
      - Si hora_llegada <= '08:00': penalizacion = 0
      - Si hora_llegada > '08:00': penalizacion = minutos_tarde * 0.5
    
    Args:
        hora_llegada: Hora de llegada en formato 'HH:MM'
        hora_limite: Hora límite (por defecto '08:00')
    
    Returns:
        Penalización en minutos ponderados
    """
    minutos_tarde = minutos_despues_de_limite(hora_llegada, hora_limite)
    
    if minutos_tarde <= 0:
        penalizacion = 0
    else:
        penalizacion = minutos_tarde * 0.5
    
    return penalizacion


def calcular_costo_total(solucion: Dict[str, Any]) -> float:
    """
    Calcula costo total de la solución.
    
    Suma costos de todas las rutas + cargo extra por transbordo (si aplica).
    En Bogotá, el primer transbordo es gratis con Tullave.
    A partir del segundo transbordo, se asume un pasaje adicional a tarifa 2026.
    
    Args:
        solucion: Dict con 'rutas_secuencia' y 'num_transbordes'
    
    Returns:
        Costo total en pesos
    """
    rutas = solucion.get('rutas_secuencia', [])
    num_transbordes = solucion.get('num_transbordes', 0)
    
    # Sumar costo de todas las rutas
    costo_base = sum(ruta.get('costo', TARIFA_PASAJE_INTEGRADO_2026_COP) for ruta in rutas)
    
    # En hora pico con transbordo, puede haber penalización de tiempo
    costo_transbordo = 0
    if num_transbordes > 1:
        # A partir del segundo transbordo, cobran de nuevo
        costo_transbordo = (num_transbordes - 1) * TARIFA_PASAJE_INTEGRADO_2026_COP
    
    costo_total = costo_base + costo_transbordo
    
    return costo_total


def calcular_distancia_total(solucion: Dict[str, Any]) -> float:
    """
    Calcula distancia total de la solución.
    
    Args:
        solucion: Dict con 'rutas_secuencia'
    
    Returns:
        Distancia total en km
    """
    rutas = solucion.get('rutas_secuencia', [])
    distancia_total = sum(ruta.get('distancia_km', 0) for ruta in rutas)
    return round(distancia_total, 2)


def calcular_tiempo_total(solucion: Dict[str, Any]) -> float:
    """
    Calcula tiempo total de viaje.
    
    Suma tiempo de viaje de todas las rutas + tiempo de espera en transbordo.
    
    Args:
        solucion: Dict con 'rutas_secuencia' y 'tiempo_transbordo_minutos'
    
    Returns:
        Tiempo total en minutos
    """
    rutas = solucion.get('rutas_secuencia', [])
    tiempo_viaje = sum(ruta.get('tiempo_minutos', 0) for ruta in rutas)
    
    tiempo_transbordo = solucion.get('tiempo_transbordo_minutos', 0)
    
    tiempo_total = tiempo_viaje + tiempo_transbordo
    
    return round(tiempo_total, 1)


def penalizacion_por_transbordo(num_transbordes: int) -> float:
    """
    Penalización por número de transbordes (penaliza múltiples cambios).
    
    - Sin transbordo (0): 0 puntos
    - 1 transbordo: 50 puntos (permitido)
    - > 1 transbordo: 200 puntos (evitar)
    
    Args:
        num_transbordes: Cantidad de transbordes
    
    Returns:
        Penalización
    """
    if num_transbordes == 0:
        return 0
    elif num_transbordes == 1:
        return 50
    else:
        return 200


def penalizacion_por_ocupacion(ocupacion_maxima: float) -> float:
    """
    Penalización si ocupación está muy alta en hora pico.
    
    - ocupacion <= 0.8: 0 puntos
    - 0.8 < ocupacion <= 0.9: 100 puntos (incómodo)
    - ocupacion > 0.9: 300 puntos (muy lleno, evitar)
    
    Args:
        ocupacion_maxima: Ocupación máxima en las rutas de la solución
    
    Returns:
        Penalización
    """
    if ocupacion_maxima <= 0.8:
        return 0
    elif ocupacion_maxima <= 0.9:
        return 100
    else:
        return 300


def penalizacion_por_violar_restricciones(solucion: Dict[str, Any]) -> float:
    """
    Penalización por violar restricciones duras.
    
    Restricciones duras (violarlas es muy costoso):
    - Llegar > 08:00 (penalización por tiempo ya la cubre)
    - > 1 transbordo (penalización de transbordo lo cubre)
    - Ocupación > 0.95 en hora pico (bus imposible de subir)
    
    Returns:
        Penalización adicional
    """
    penalizacion = 0
    
    # Si hora llegada > 08:00 y ya se llegó tarde
    hora_llegada = solucion.get('hora_llegada', '08:00')
    minutos_tarde = minutos_despues_de_limite(hora_llegada, '08:00')
    if minutos_tarde > 30:  # Más de 30 minutos tarde es crítico
        penalizacion += 500
    
    # Si hay múltiples transbordes
    if solucion.get('num_transbordes', 0) > 1:
        penalizacion += 200
    
    # Si ocupación es imposible (> 0.95)
    ocupacion_max = max(
        ruta.get('ocupacion', 0.5) 
        for ruta in solucion.get('rutas_secuencia', [])
    ) if solucion.get('rutas_secuencia') else 0
    
    if ocupacion_max > 0.95:
        penalizacion += 1000  # Muy alto, es inviable
    
    return penalizacion


# ===== MÉTRICAS DE CALIDAD =====

def calidad_solucion(solucion: Dict[str, Any]) -> str:
    """
    Clasifica una solución como: Excelente, Bueno, Aceptable, Pobre.
    
    Umbrales ajustados a Z con costo en pesos COP (tarifa ~3550 por tramo en 2026):
    - Z < 1600: Excelente
    - 1600 <= Z < 2900: Bueno
    - 2900 <= Z < 4200: Aceptable
    - Z >= 4200: Pobre
    
    Args:
        solucion: Dict con valor 'Z'
    
    Returns:
        Clasificación en string
    """
    Z = solucion.get('Z', 0)
    
    if Z < 1600:
        return 'Excelente'
    elif Z < 2900:
        return 'Bueno'
    elif Z < 4200:
        return 'Aceptable'
    else:
        return 'Pobre'


def mejora_vs_base(Z_nueva: float, Z_base: float) -> float:
    """
    Calcula mejora porcentual de una solución vs una baseline.
    
    Mejora % = ((Z_base - Z_nueva) / Z_base) * 100
    
    Positivo = mejora, Negativo = empeoramiento
    
    Args:
        Z_nueva: Valor Z de la solución nueva
        Z_base: Valor Z de la solución baseline
    
    Returns:
        Porcentaje de mejora
    """
    if Z_base == 0:
        return 0
    
    mejora_pct = ((Z_base - Z_nueva) / Z_base) * 100
    return round(mejora_pct, 2)


def resumen_objetivo(solucion: Dict[str, Any], verbose: bool = False) -> Dict[str, Any]:
    """
    Genera resumen completo de la evaluación de la solución.
    
    Args:
        solucion: Solución a evaluar
        verbose: Si True, imprime también en pantalla
    
    Returns:
        Dict con componentes de Z y evaluación
    """
    distancia = solucion.get('distancia_total_km', 0)
    costo = solucion.get('costo_total', 0)
    hora_llegada = solucion.get('hora_llegada', '08:00')
    
    penalizacion_tiempo = calcular_penalizacion_tiempo(hora_llegada)
    Z = calcular_Z(solucion, w1=0.4, w2=0.4, w3=0.2)
    
    w1, w2, w3 = 0.4, 0.4, 0.2
    componente_distancia = w1 * distancia
    componente_costo = w2 * costo
    componente_tiempo = w3 * penalizacion_tiempo
    
    calidad = calidad_solucion({'Z': Z})
    
    resumen = {
        'distancia_km': distancia,
        'costo_pesos': costo,
        'penalizacion_tiempo': penalizacion_tiempo,
        'componente_distancia': round(componente_distancia, 2),
        'componente_costo': round(componente_costo, 2),
        'componente_tiempo': round(componente_tiempo, 2),
        'Z_total': Z,
        'calidad': calidad,
        'hora_llegada': hora_llegada,
        'num_transbordes': solucion.get('num_transbordes', 0),
    }
    
    if verbose:
        print("\n=== ANÁLISIS FUNCIÓN OBJETIVO ===")
        print(f"Distancia: {distancia} km (componente: {componente_distancia})")
        print(f"Costo: ${costo} (componente: {componente_costo})")
        print(f"Penalización tiempo: {penalizacion_tiempo} (componente: {componente_tiempo})")
        print(f"\nZ TOTAL: {Z}")
        print(f"Calidad: {calidad}")
    
    return resumen


# ===== PRUEBAS =====

if __name__ == '__main__':
    print("=== FUNCIONES OBJETIVO - PRUEBAS ===\n")
    
    # Solución de ejemplo
    tarifa = TARIFA_PASAJE_INTEGRADO_2026_COP
    solucion_ejemplo = {
        'distancia_total_km': 12.3,
        'costo_total': 2 * tarifa,
        'hora_llegada': '07:20',
        'num_transbordes': 1,
        'rutas_secuencia': [
            {'distancia_km': 5.5, 'costo': tarifa, 'tiempo_minutos': 15, 'ocupacion': 0.6},
            {'distancia_km': 6.8, 'costo': tarifa, 'tiempo_minutos': 13, 'ocupacion': 0.85},
        ],
        'tiempo_transbordo_minutos': 7,
    }
    
    # Calcular Z
    Z = calcular_Z(solucion_ejemplo)
    print(f"Z (función objetivo): {Z}\n")
    
    # Componentes
    print("Componentes de Z:")
    print(f"  Distancia: 12.3 km × 0.4 = {0.4 * 12.3}")
    print(f"  Costo: ${2 * tarifa} × 0.4 = {0.4 * 2 * tarifa}")
    penalizacion = calcular_penalizacion_tiempo('07:20', '08:00')
    print(f"  Penalización tiempo: {penalizacion} × 0.2 = {0.2 * penalizacion}")
    
    # Calidad
    print(f"\nCalidad de la solución: {calidad_solucion({'Z': Z})}\n")
    
    # Resumen
    resumen = resumen_objetivo(solucion_ejemplo, verbose=True)
