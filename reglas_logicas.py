from typing import Dict, Any, List, Tuple
from datos_bogota import (
    obtener_ruta, obtener_obras_activas, obtener_rutas_alternativas,
    obtener_rutas_conectan
)
from utils import es_hora_pico, calcular_ocupacion_dinamica


class BaseConocimiento:
    """
    Motor de reglas IF-THEN para toma de decisiones en enrutamiento.
    """
    
    def __init__(self):
        self.reglas_aplicadas = []
        self.soluciones_filtradas = []
    
    
    def regla_1_descartar_por_obras(self, rutas_candidatas: List[Dict[str, Any]], 
                                    fecha: str) -> List[Dict[str, Any]]:
        """
        IF (ruta tipo = TransMilenio OR zonal) 
        AND (ruta pasa por zona con obra) 
        AND (obra vigente en fecha)
        THEN descartar_ruta, usar_alternativa()
        
        Especificación: "Obra Séptima 121-119 bloqueando"
        """
        rutas_validas = []
        obras_activas = obtener_obras_activas(fecha)
        
        for ruta in rutas_candidatas:
            ruta_id = ruta.get('id')
            esta_bloqueada = False
            
            for obra in obras_activas:
                if ruta_id in obra.get('rutas_afectadas', []):
                    esta_bloqueada = True
                    self.reglas_aplicadas.append({
                        'regla': 'R1_descartar_por_obras',
                        'ruta_afectada': ruta_id,
                        'obra': obra['nombre'],
                        'accion': 'descartada'
                    })
                    break
            
            if not esta_bloqueada:
                rutas_validas.append(ruta)
        
        return rutas_validas
    
    
    def regla_2_esperar_si_lleno_hora_pico(self, ruta: Dict[str, Any], 
                                            hora: str,
                                            ocupacion_max: float = 0.8) -> Tuple[bool, str]:
        """
        IF (es_hora_pico == True) 
        AND (ruta.ocupacion > ocupacion_max)
        THEN esperar_proximo_bus(tiempo_espera = 5-10 min)
        
        Retorna: (puede_subir, mensaje)
        """
        if not es_hora_pico(hora):
            return True, "No es hora pico"
        
        ocupacion_actual = ruta.get('ocupacion', 0.5)
        
        if ocupacion_actual > ocupacion_max:
            self.reglas_aplicadas.append({
                'regla': 'R2_esperar_si_lleno',
                'ruta_id': ruta.get('id'),
                'ocupacion': ocupacion_actual,
                'accion': 'esperar_bus'
            })
            return False, f"Bus lleno ({ocupacion_actual:.0%}), esperar próximo"
        
        return True, f"Ocupación OK ({ocupacion_actual:.0%})"
    
    
    def regla_3_no_multiples_transbordes(self, solucion: Dict[str, Any]) -> Tuple[bool, str]:
        """
        IF (num_transbordes > 1)
        THEN restriccion_violada(), penalizar_solucion()
        
        Retorna: (cumple_restriccion, mensaje)
        """
        num_transbordes = solucion.get('num_transbordes', 0)
        
        if num_transbordes > 1:
            self.reglas_aplicadas.append({
                'regla': 'R3_no_multiples_transbordes',
                'num_transbordes': num_transbordes,
                'accion': 'rechazar_solucion'
            })
            return False, f"Múltiples transbordes ({num_transbordes}) no permitidos"
        
        return True, f"Transbordes OK ({num_transbordes} <= 1)"
    
    
    def regla_4_penalizar_tarde(self, solucion: Dict[str, Any], 
                               hora_limite: str = '08:00') -> Tuple[float, str]:
        """
        IF (hora_llegada > 08:00)
        THEN penalizacion = minutos_tarde * 0.5
        
        Retorna: (penalizacion, mensaje)
        """
        from utils import minutos_despues_de_limite
        
        hora_llegada = solucion.get('hora_llegada', '08:00')
        minutos_tarde = minutos_despues_de_limite(hora_llegada, hora_limite)
        
        if minutos_tarde > 0:
            penalizacion = minutos_tarde * 0.5
            self.reglas_aplicadas.append({
                'regla': 'R4_penalizar_tarde',
                'hora_llegada': hora_llegada,
                'minutos_tarde': minutos_tarde,
                'penalizacion': penalizacion
            })
            return penalizacion, f"Llega tarde {minutos_tarde} min, penalización {penalizacion}"
        
        return 0, "Llega a tiempo"
    
    
    def regla_5_preferir_tm_distancia_larga(self, rutas_candidatas: List[Dict[str, Any]],
                                            distancia_umbral: float = 5.0) -> List[Dict[str, Any]]:
        """
        IF (distancia_directa > 5 km) 
        AND (existe_ruta_TM_disponible())
        THEN priorizar_ruta_TM()
        
        Retorna rutas reordenadas priorizando TransMilenio.
        """
        rutas_tm = []
        rutas_otras = []
        
        distancia_total = sum(r.get('distancia_km', 0) for r in rutas_candidatas)
        
        if distancia_total > distancia_umbral:
            for ruta in rutas_candidatas:
                if ruta.get('tipo') == 'TransMilenio':
                    rutas_tm.append(ruta)
                    self.reglas_aplicadas.append({
                        'regla': 'R5_preferir_tm',
                        'ruta_id': ruta.get('id'),
                        'distancia_total': distancia_total,
                        'accion': 'priorizar_tm'
                    })
                else:
                    rutas_otras.append(ruta)
        else:
            return rutas_candidatas
        
        return rutas_tm + rutas_otras
    
    
    def regla_6_aumentar_tiempo_transbordo_pico(self, solucion: Dict[str, Any],
                                                hora_salida: str,
                                                tiempo_base: float = 10.0) -> float:
        """
        IF (es_hora_pico == True) 
        AND (num_transbordes == 1)
        THEN tiempo_transbordo += 7 minutos
        
        Retorna tiempo de transbordo ajustado.
        """
        num_transbordes = solucion.get('num_transbordes', 0)
        
        if es_hora_pico(hora_salida) and num_transbordes > 0:
            tiempo_ajustado = tiempo_base + 7  # +7 min en hora pico
            self.reglas_aplicadas.append({
                'regla': 'R6_aumentar_tiempo_transbordo',
                'es_hora_pico': True,
                'tiempo_base': tiempo_base,
                'tiempo_ajustado': tiempo_ajustado
            })
            return tiempo_ajustado
        
        return tiempo_base
    
    
    def regla_7_bloquear_ruta_muy_llena(self, rutas_candidatas: List[Dict[str, Any]],
                                        hora: str,
                                        ocupacion_critica: float = 0.95) -> List[Dict[str, Any]]:
        """
        IF (es_hora_pico == True) 
        AND (ocupacion_bus > 0.95)
        THEN ruta_no_disponible()
        
        Retorna solo rutas con ocupación < crítica.
        """
        if not es_hora_pico(hora):
            return rutas_candidatas
        
        rutas_disponibles = []
        
        for ruta in rutas_candidatas:
            ocupacion = ruta.get('ocupacion', 0.5)
            
            if ocupacion >= ocupacion_critica:
                self.reglas_aplicadas.append({
                    'regla': 'R7_bloquear_muy_llena',
                    'ruta_id': ruta.get('id'),
                    'ocupacion': ocupacion,
                    'accion': 'bloquear'
                })
            else:
                rutas_disponibles.append(ruta)
        
        return rutas_disponibles
    
    
    def aplicar_todas_reglas(self, solucion: Dict[str, Any],
                            fecha: str,
                            hora_salida: str) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
        """
        Aplica todas las 7 reglas a una solución.
        Retorna solución ajustada y log de reglas aplicadas.
        """
        self.reglas_aplicadas = []
        solucion_ajustada = solucion.copy()
        
        rutas = solucion.get('rutas_secuencia', [])
        
        rutas = self.regla_1_descartar_por_obras(rutas, fecha)
        solucion_ajustada['rutas_secuencia'] = rutas
        
        cumple_r3, msg_r3 = self.regla_3_no_multiples_transbordes(solucion_ajustada)
        if not cumple_r3:
            solucion_ajustada['regla_3_violada'] = True
        
        penalizacion_r4, msg_r4 = self.regla_4_penalizar_tarde(solucion_ajustada)
        solucion_ajustada['penalizacion_regla_4'] = penalizacion_r4
        
        rutas = self.regla_5_preferir_tm_distancia_larga(rutas)
        solucion_ajustada['rutas_secuencia'] = rutas
        
        tiempo_transbordo_ajustado = self.regla_6_aumentar_tiempo_transbordo_pico(
            solucion_ajustada, hora_salida
        )
        solucion_ajustada['tiempo_transbordo_minutos'] = tiempo_transbordo_ajustado
        
        rutas = self.regla_7_bloquear_ruta_muy_llena(rutas, hora_salida)
        solucion_ajustada['rutas_secuencia'] = rutas
        
        for i, ruta in enumerate(rutas):
            puede_subir, msg_r2 = self.regla_2_esperar_si_lleno_hora_pico(ruta, hora_salida)
            if not puede_subir:
                solucion_ajustada[f'ruta_{i}_requiere_espera'] = True
        
        return solucion_ajustada, self.reglas_aplicadas
    
    
    def obtener_resumen_reglas(self, verbose: bool = False) -> Dict[str, Any]:
        """
        Genera resumen de reglas aplicadas.
        """
        resumen = {
            'total_reglas_aplicadas': len(self.reglas_aplicadas),
            'reglas': self.reglas_aplicadas
        }
        
        if verbose:
            print("\n=== RESUMEN REGLAS APLICADAS ===")
            print(f"Total: {resumen['total_reglas_aplicadas']} eventos")
            
            for evento in self.reglas_aplicadas:
                print(f"\n{evento['regla']}:")
                for clave, valor in evento.items():
                    if clave != 'regla':
                        print(f"  {clave}: {valor}")
        
        return resumen


if __name__ == '__main__':
    print("=== REGLAS LÓGICAS - PRUEBAS ===\n")
    
    bc = BaseConocimiento()
    
    solucion_test = {
        'punto_A': 1,
        'punto_B': 6,
        'hora_llegada': '08:15',
        'num_transbordes': 1,
        'rutas_secuencia': [
            {'id': 101, 'tipo': 'SITP_zonal', 'distancia_km': 5.5, 'ocupacion': 0.6},
            {'id': 'TM-K', 'tipo': 'TransMilenio', 'distancia_km': 7.0, 'ocupacion': 0.85},
        ],
        'tiempo_transbordo_minutos': 10,
    }
    
    print("Solución original:")
    print(f"  Rutas: {[r['id'] for r in solucion_test['rutas_secuencia']]}")
    print(f"  Hora llegada: {solucion_test['hora_llegada']}")
    print(f"  Transbordes: {solucion_test['num_transbordes']}\n")
    
    solucion_ajustada, log = bc.aplicar_todas_reglas(solucion_test, '2026-03-30', '07:15')
    
    print("Solución después de aplicar reglas:")
    print(f"  Rutas: {[r['id'] for r in solucion_ajustada['rutas_secuencia']]}")
    print(f"  Tiempo transbordo ajustado: {solucion_ajustada.get('tiempo_transbordo_minutos', 10)} min\n")
    
    bc.obtener_resumen_reglas(verbose=True)
