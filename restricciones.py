from typing import Dict, Any, Tuple, List
from utils import es_hora_pico, minutos_despues_de_limite, fecha_esta_dentro_rango
from datos_bogota import obtener_ruta, obtener_obras_activas


def validar_maximo_transbordo(solucion: Dict[str, Any], max_transbordes: int = 1) -> Tuple[bool, str]:
    """
    Valida que número de transbordes <= máximo permitido.
    
    En Bogotá con Tullave, el primer transbordo es gratis.
    Si hay > 1 transbordo, cobran de nuevo.
    
    Args:
        solucion: Dict con 'num_transbordes'
        max_transbordes: Máximo permitido (por defecto 1)
    
    Returns:
        Tuple (bool: cumple, str: mensaje)
    """
    num_transbordes = solucion.get('num_transbordes', 0)
    
    if num_transbordes <= max_transbordes:
        return True, f"Transbordes OK: {num_transbordes} <= {max_transbordes}"
    else:
        return False, f"Restricción violada: {num_transbordes} transbordes > {max_transbordes} permitido"


def validar_llegar_antes_8am(solucion: Dict[str, Any], 
                             hora_limite: str = '08:00') -> Tuple[bool, str]:
    """
    Valida que hora de llegada sea <= 08:00 AM.
    
    "siempre llegar al lugar B antes de las 8am"
    
    Args:
        solucion: Dict con 'hora_llegada'
        hora_limite: Hora límite (por defecto '08:00')
    
    Returns:
        Tuple (bool: cumple, str: mensaje)
    """
    hora_llegada = solucion.get('hora_llegada', '08:00')
    minutos_tarde = minutos_despues_de_limite(hora_llegada, hora_limite)
    
    if minutos_tarde <= 0:
        return True, f"Hora OK: llega a {hora_llegada} (antes de {hora_limite})"
    else:
        return False, f"Restricción violada: llega a {hora_llegada} ({minutos_tarde} min tarde)"


def validar_ocupacion_hora_pico(solucion: Dict[str, Any], 
                                hora_salida: str,
                                ocupacion_max: float = 0.8) -> Tuple[bool, str, int]:
    """
    Valida que en hora pico [06:00-08:00], ocupación <= ocupacion_max.
    
    Si no se cumple, sugiere esperar N buses.
    
    "en hora pico, buses tan llenos que debe dejar pasar 1 o 2 buses"
    
    Args:
        solucion: Dict con 'rutas_secuencia'
        hora_salida: Hora de salida en formato 'HH:MM'
        ocupacion_max: Ocupación máxima permitida (por defecto 0.8)
    
    Returns:
        Tuple (bool: cumple, str: mensaje, int: buses a esperar)
    """
    rutas = solucion.get('rutas_secuencia', [])
    
    if not es_hora_pico(hora_salida):
        return True, "No es hora pico, sin restricción de ocupación", 0
    
    buses_esperar = 0
    ocupacion_max_encontrada = 0
    
    for ruta in rutas:
        ocupacion = ruta.get('ocupacion', 0.0)
        ocupacion_max_encontrada = max(ocupacion_max_encontrada, ocupacion)
        
        if ocupacion > ocupacion_max:
            buses_esperar += 1
    
    if ocupacion_max_encontrada <= ocupacion_max:
        return True, f"Ocupación OK: max {ocupacion_max_encontrada:.2f} <= {ocupacion_max}", 0
    else:
        return (False, 
                f"Ocupación alta en hora pico: {ocupacion_max_encontrada:.2f} > {ocupacion_max}. Esperar {buses_esperar} buses", 
                buses_esperar)


def validar_obra_no_bloquea(solucion: Dict[str, Any], 
                            fecha: str) -> Tuple[bool, str]:
    """
    Valida que ninguna ruta esté bloqueada por una obra vigente.
    
    "obras en la ciudad actuales en 2026" como restricción
    
    Args:
        solucion: Dict con 'rutas_secuencia'
        fecha: Fecha de viaje en formato 'YYYY-MM-DD'
    
    Returns:
        Tuple (bool: cumple, str: mensaje)
    """
    rutas_secuencia = solucion.get('rutas_secuencia', [])
    obras_activas = obtener_obras_activas(fecha)
    
    rutas_ids = []
    for ruta in rutas_secuencia:
        ruta_id = ruta.get('id')
        if ruta_id:
            rutas_ids.append(ruta_id)
    
    for obra in obras_activas:
        rutas_afectadas = obra.get('rutas_afectadas', [])
        for ruta_id in rutas_ids:
            if ruta_id in rutas_afectadas:
                return (False, 
                        f"Restricción violada: Ruta {ruta_id} bloqueada por obra '{obra['nombre']}'")
    
    return True, "Obras: ninguna ruta afectada"


def validar_punto_A_distinto_B(punto_A: int, punto_B: int) -> Tuple[bool, str]:
    """
    Valida que punto de origen sea diferente al de destino.
    
    Args:
        punto_A: ID parada origen
        punto_B: ID parada destino
    
    Returns:
        Tuple (bool: cumple, str: mensaje)
    """
    if punto_A != punto_B:
        return True, f"Puntos OK: A={punto_A} != B={punto_B}"
    else:
        return False, f"Restricción violada: Punto A = Punto B = {punto_A}"


def es_solucion_factible(solucion: Dict[str, Any], 
                        grafo: Dict[str, Any],
                        fecha: str,
                        hora_salida: str,
                        verbose: bool = False) -> Tuple[bool, Dict[str, Any]]:
    """
    Valida que una solución cumpla TODAS las restricciones.
    
    Retorna un reporte detallado de cada restricción.
    
    Args:
        solucion: Solución a validar
        grafo: Grafo del transporte (para datos)
        fecha: Fecha del viaje 'YYYY-MM-DD'
        hora_salida: Hora de salida 'HH:MM'
        verbose: Si True, imprime resultados
    
    Returns:
        Tuple (bool: es_factible, Dict: reporte de restricciones)
    """
    reporte = {
        'es_factible': True,
        'restricciones': {},
        'violaciones': [],
    }
    
    cumple_r1, msg_r1 = validar_maximo_transbordo(solucion)
    reporte['restricciones']['R1_maximo_transbordo'] = {'cumple': cumple_r1, 'mensaje': msg_r1}
    if not cumple_r1:
        reporte['violaciones'].append('R1_maximo_transbordo')
        reporte['es_factible'] = False
    
    cumple_r2, msg_r2 = validar_llegar_antes_8am(solucion)
    reporte['restricciones']['R2_llegar_antes_8am'] = {'cumple': cumple_r2, 'mensaje': msg_r2}
    if not cumple_r2:
        reporte['violaciones'].append('R2_llegar_antes_8am')
        reporte['es_factible'] = False
    
    cumple_r3, msg_r3, buses_esperar = validar_ocupacion_hora_pico(solucion, hora_salida)
    reporte['restricciones']['R3_ocupacion_hora_pico'] = {
        'cumple': cumple_r3, 
        'mensaje': msg_r3,
        'buses_esperar': buses_esperar
    }
    if not cumple_r3:
        reporte['violaciones'].append('R3_ocupacion_hora_pico')

    cumple_r4, msg_r4 = validar_obra_no_bloquea(solucion, fecha)
    reporte['restricciones']['R4_obra_no_bloquea'] = {'cumple': cumple_r4, 'mensaje': msg_r4}
    if not cumple_r4:
        reporte['violaciones'].append('R4_obra_no_bloquea')
        reporte['es_factible'] = False
    
    punto_A = solucion.get('punto_A')
    punto_B = solucion.get('punto_B')
    if punto_A and punto_B:
        cumple_r5, msg_r5 = validar_punto_A_distinto_B(punto_A, punto_B)
        reporte['restricciones']['R5_puntos_distintos'] = {'cumple': cumple_r5, 'mensaje': msg_r5}
        if not cumple_r5:
            reporte['violaciones'].append('R5_puntos_distintos')
            reporte['es_factible'] = False
    else:
        reporte['restricciones']['R5_puntos_distintos'] = {'cumple': False, 'mensaje': 'Falta punto_A o punto_B'}
        reporte['violaciones'].append('R5_puntos_distintos')
        reporte['es_factible'] = False
    
    if verbose:
        print("\n=== VALIDACIÓN DE RESTRICCIONES ===")
        for r_nombre, r_info in reporte['restricciones'].items():
            estado = "✓" if r_info['cumple'] else "✗"
            print(f"{estado} {r_nombre}: {r_info['mensaje']}")
        
        if reporte['violaciones']:
            print(f"\nViolaciones encontradas: {len(reporte['violaciones'])}")
            for v in reporte['violaciones']:
                print(f"  - {v}")
        else:
            print("\nTodas las restricciones cumplidas ✓")
        
        print(f"\nSolución factible: {'SÍ' if reporte['es_factible'] else 'NO'}")
    
    return reporte['es_factible'], reporte


def reparar_solucion_ocupacion(solucion: Dict[str, Any], 
                               hora_salida: str) -> Tuple[Dict[str, Any], str]:
    """
    Intenta reparar una solución si falla por ocupación en hora pico.
    
    Opción: esperar N minutos hasta que bajen ocupaciones.
    
    Args:
        solucion: Solución actual
        hora_salida: Hora de salida
    
    Returns:
        Tuple (solución_reparada, mensaje)
    """
    from utils import sumar_minutos_a_hora
    
    cumple, msg, buses_esperar = validar_ocupacion_hora_pico(solucion, hora_salida)
    
    if cumple:
        return solucion, "No requiere reparación (ocupación OK)"
    
    minutos_espera = buses_esperar * 5  # ~5 min por bus
    nueva_hora_salida = sumar_minutos_a_hora(hora_salida, minutos_espera)
    
    solucion_reparada = solucion.copy()
    
    rutas_reparadas = []
    for ruta in solucion.get('rutas_secuencia', []):
        ruta_rep = ruta.copy()
        ruta_rep['ocupacion'] = min(ruta_rep.get('ocupacion', 0.7) * 0.85, 0.95)
        rutas_reparadas.append(ruta_rep)
    
    solucion_reparada['rutas_secuencia'] = rutas_reparadas
    solucion_reparada['hora_salida_original'] = hora_salida
    solucion_reparada['hora_salida_ajustada'] = nueva_hora_salida
    
    msg_reparacion = f"Solución reparada: esperar {buses_esperar} buses (~{minutos_espera} min), salida ajustada a {nueva_hora_salida}"
    
    return solucion_reparada, msg_reparacion


if __name__ == '__main__':
    print("=== RESTRICCIONES - PRUEBAS ===\n")
    
    solucion_test = {
        'punto_A': 1,
        'punto_B': 6,
        'hora_llegada': '07:20',
        'num_transbordes': 1,
        'rutas_secuencia': [
            {'id': 101, 'ocupacion': 0.6},
            {'id': 'TM-K', 'ocupacion': 0.85},
        ],
    }
    
    print("R1 - Máximo transbordo:")
    cumple, msg = validar_maximo_transbordo(solucion_test)
    print(f"  Cumple: {cumple}, {msg}\n")
    
    print("R2 - Llegar antes 8am:")
    cumple, msg = validar_llegar_antes_8am(solucion_test)
    print(f"  Cumple: {cumple}, {msg}\n")
    
    print("R3 - Ocupación hora pico:")
    cumple, msg, buses = validar_ocupacion_hora_pico(solucion_test, '07:15')
    print(f"  Cumple: {cumple}, {msg}, Buses a esperar: {buses}\n")
    
    print("R5 - Puntos distintos:")
    cumple, msg = validar_punto_A_distinto_B(1, 6)
    print(f"  Cumple: {cumple}, {msg}\n")
    
    print("=== VALIDACIÓN INTEGRAL ===")
    es_factible, reporte = es_solucion_factible(solucion_test, {}, '2026-03-30', '07:15', verbose=True)
